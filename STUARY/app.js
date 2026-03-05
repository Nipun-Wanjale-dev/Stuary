// Offline Knowledge Base
let knowledgeBase = [];
let noteIdCounter = 0;

// DOM Elements
const noteForm = document.getElementById('note-form');
const pageInput = document.getElementById('note-page');
const sectionInput = document.getElementById('note-section');
const textInput = document.getElementById('note-text');
const kbList = document.getElementById('kb-list');
const kbCount = document.getElementById('kb-count');

const chatForm = document.getElementById('chat-form');
const chatInput = document.getElementById('chat-input');
const chatHistory = document.getElementById('chat-history');

// Stop words to ignore during keyword matching
const STOP_WORDS = new Set([
    'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 'from', 'has', 'he',
    'in', 'is', 'it', 'its', 'of', 'on', 'that', 'the', 'to', 'was', 'were',
    'will', 'with', 'what', 'why', 'when', 'how', 'who', 'where', 'do', 'does',
    'can', 'could', 'would', 'should', 'this', 'these', 'those', 'which'
]);

// Utility: Tokenize text into words
function tokenize(text) {
    return text.toLowerCase()
        .replace(/[^\w\s-]/g, ' ') // replace punctuation with space
        .split(/\s+/)
        .filter(word => word.length > 1 && !STOP_WORDS.has(word));
}

// Utility: Split text into sentences for more precise extraction
function getSentences(text) {
    return text.split(/(?<=[.?!])\s+/).filter(s => s.trim().length > 0);
}

// Event Listeners
noteForm.addEventListener('submit', (e) => {
    e.preventDefault();
    
    const page = pageInput.value.trim();
    const section = sectionInput.value.trim();
    const text = textInput.value.trim();

    if (!page || !text) return;

    // Create entry
    const entry = {
        id: ++noteIdCounter,
        page,
        section,
        text,
        sentences: getSentences(text).map(s => ({
            original: s,
            tokens: tokenize(s)
        })),
        tokens: tokenize(text)
    };

    knowledgeBase.push(entry);

    // Update UI
    updateKBUi();

    // Reset form
    textInput.value = '';
    
    // Create subtle success feedback
    const btn = noteForm.querySelector('button');
    const originalText = btn.innerHTML;
    btn.innerHTML = '<i data-lucide="check"></i> Added';
    lucide.createIcons();
    setTimeout(() => {
        btn.innerHTML = originalText;
        lucide.createIcons();
    }, 1500);
});

chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    
    const query = chatInput.value.trim();
    if (!query) return;

    // Display user message
    addMessageToChat('user', query);
    chatInput.value = '';

    // Simulate slight processing delay for realism
    setTimeout(() => {
        processQuery(query);
    }, 400);
});

// Auto-resize chat input
chatInput.addEventListener('input', function() {
    this.style.height = '50px';
    this.style.height = (this.scrollHeight) + 'px';
});

// Update KB UI
function updateKBUi() {
    kbCount.textContent = `${knowledgeBase.length} note(s) added`;
    kbList.innerHTML = '';

    knowledgeBase.slice().reverse().forEach(note => {
        const li = document.createElement('li');
        li.className = 'kb-item';
        
        let metaTxt = note.page;
        if (note.section) metaTxt += ` — ${note.section}`;
        
        let snippet = note.text.substring(0, 40);
        if (note.text.length > 40) snippet += '...';

        li.innerHTML = `
            <div class="kb-item-meta">${metaTxt}</div>
            <div class="kb-item-snippet">${snippet}</div>
        `;
        kbList.appendChild(li);
    });
}

// Processing Logic
function processQuery(query) {
    const queryTokens = tokenize(query);
    
    // If not enough meaning in the query
    if (queryTokens.length === 0) {
        addMessageToChat('ai', 'I do not have enough information in the notes to answer this question.');
        return;
    }

    let bestMatches = [];
    const SCORE_THRESHOLD = 0.1; // Adjust based on strictness

    // Search across all sentences in all notes
    knowledgeBase.forEach(note => {
        note.sentences.forEach(sentence => {
            let score = 0;
            // Count how many query tokens match sentence tokens
            const matchCount = queryTokens.filter(qt => sentence.tokens.includes(qt)).length;
            
            // Jaccard similarity-esque score
            if (matchCount > 0) {
                // To favor dense matches, score = matching tokens / total query tokens
                score = matchCount / queryTokens.length;
                
                // Add tiny boost if sentence specifically contains exact sequence (bonus)
                if (sentence.original.toLowerCase().includes(query.toLowerCase())) {
                    score += 0.5;
                }
            }

            if (score > SCORE_THRESHOLD) {
                bestMatches.push({
                    text: sentence.original,
                    score: score,
                    page: note.page,
                    section: note.section
                });
            }
        });
    });

    // Sort by score descending
    bestMatches.sort((a, b) => b.score - a.score);

    // Filter duplicates or very similar sentences
    const uniqueMatches = [];
    const seenTexts = new Set();
    
    for (const match of bestMatches) {
        const lower = match.text.toLowerCase();
        if (!seenTexts.has(lower)) {
            seenTexts.add(lower);
            uniqueMatches.push(match);
        }
    }

    if (uniqueMatches.length === 0) {
        addMessageToChat('ai', 'I do not have enough information in the notes to answer this question.');
        return;
    }

    // Synthesize Answer
    // We will extract the top 1-3 matching sentences to form the answer
    const topSentences = uniqueMatches.slice(0, 3);
    const answerText = topSentences.map(m => m.text).join(' ');

    // Collect sources
    const sourcesSet = new Set();
    topSentences.forEach(m => {
        let source = m.page;
        if (m.section) source += `, Section "${m.section}"`;
        sourcesSet.add(source);
    });

    const sourcesHtml = Array.from(sourcesSet).map(s => `<div>${s}</div>`).join('');

    const formattedResponse = `
        <div style="white-space: pre-wrap;">Answer:\n${answerText}</div>
        <div class="ans-source">
            <strong>Sources:</strong>
            ${sourcesHtml}
        </div>
    `;

    addMessageToChat('ai', formattedResponse, true);
}

// Add message to chat UI
function addMessageToChat(role, content, isHtml = false) {
    const div = document.createElement('div');
    div.className = `message ${role}-msg`;
    
    // Set icon
    const iconName = role === 'user' ? 'user' : 'bot';
    
    // Create inner structure
    div.innerHTML = `
        <div class="avatar"><i data-lucide="${iconName}"></i></div>
        <div class="msg-content"></div>
    `;
    
    // Safely inject content
    const msgContent = div.querySelector('.msg-content');
    if (isHtml) {
        msgContent.innerHTML = content;
    } else {
        msgContent.textContent = content; // prevents XSS for simple text
    }

    chatHistory.appendChild(div);
    lucide.createIcons();
    
    // Scroll to bottom
    chatHistory.scrollTop = chatHistory.scrollHeight;
}
