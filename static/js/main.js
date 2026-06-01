document.addEventListener("DOMContentLoaded", function () {
    // 1. Theme Management (Light / Dark)
    const themeToggleBtn = document.getElementById("theme-toggle");
    const themeIcon = document.getElementById("theme-icon");
    
    // Check local storage for theme preference
    const savedTheme = localStorage.getItem("theme") || "light";
    document.documentElement.setAttribute("data-theme", savedTheme);
    updateThemeIcon(savedTheme);

    if (themeToggleBtn) {
        themeToggleBtn.addEventListener("click", function () {
            const currentTheme = document.documentElement.getAttribute("data-theme");
            const newTheme = currentTheme === "dark" ? "light" : "dark";
            
            document.documentElement.setAttribute("data-theme", newTheme);
            localStorage.setItem("theme", newTheme);
            updateThemeIcon(newTheme);
            
            // Dispatch a themeChanged event to notify other components (e.g. Chart.js)
            window.dispatchEvent(new CustomEvent("themeChanged", { detail: { theme: newTheme } }));
        });
    }

    function updateThemeIcon(theme) {
        if (!themeIcon) return;
        if (theme === "dark") {
            themeIcon.className = "bi bi-sun-fill text-warning";
        } else {
            themeIcon.className = "bi bi-moon-stars-fill text-primary";
        }
    }

    // 2. Sidebar Collapse Management
    const sidebar = document.getElementById("sidebar");
    const sidebarCollapse = document.getElementById("sidebarCollapse");

    // Initialize sidebar collapsed state on desktop on load
    if (sidebar && window.innerWidth > 768) {
        const isCollapsed = localStorage.getItem("sidebarCollapsed") === "true";
        if (isCollapsed) {
            sidebar.classList.add("collapsed");
        } else {
            sidebar.classList.remove("collapsed");
        }
    }

    // Responsive toggle click listener
    if (sidebarCollapse && sidebar) {
        sidebarCollapse.addEventListener("click", function () {
            if (window.innerWidth <= 768) {
                sidebar.classList.toggle("active");
            } else {
                sidebar.classList.toggle("collapsed");
                localStorage.setItem("sidebarCollapsed", sidebar.classList.contains("collapsed"));
            }
        });
    }

    // 3. Dynamic Fee Calculations (Module 5)
    const tuitionInput = document.getElementById("tuition_fee");
    const hostelInput = document.getElementById("hostel_fee");
    const transportInput = document.getElementById("transport_fee");
    const totalInput = document.getElementById("total_fee");

    function calculateTotalFee() {
        if (!totalInput) return;
        const tuition = parseFloat(tuitionInput.value) || 0;
        const hostel = parseFloat(hostelInput.value) || 0;
        const transport = parseFloat(transportInput.value) || 0;
        const total = tuition + hostel + transport;
        totalInput.value = total.toFixed(2);
    }

    if (tuitionInput && hostelInput && transportInput) {
        tuitionInput.addEventListener("input", calculateTotalFee);
        hostelInput.addEventListener("input", calculateTotalFee);
        transportInput.addEventListener("input", calculateTotalFee);
    }

    // 4. Form Validation Auto-Feedback
    const forms = document.querySelectorAll(".needs-validation");
    Array.from(forms).forEach((form) => {
        form.addEventListener(
            "submit",
            (event) => {
                if (!form.checkValidity()) {
                    event.preventDefault();
                    event.stopPropagation();
                }
                form.classList.add("was-validated");
            },
            false
        );
    });

    // 5. AI Chatbot Assistant Logic
    const chatbotBubbleBtn = document.getElementById("chatbotBubbleBtn");
    const chatbotWindow = document.getElementById("chatbotWindow");
    const chatbotCloseBtn = document.getElementById("chatbotCloseBtn");
    const chatbotForm = document.getElementById("chatbotForm");
    const chatbotInput = document.getElementById("chatbotInput");
    const chatbotMessages = document.getElementById("chatbotMessages");

    const suggestionsData = {
        student: {
            'Academic': [
                { text: 'Show my grades', query: 'Show my grades' },
                { text: 'Show my courses', query: 'Show my courses' },
                { text: 'Generate my report card', query: 'Generate my report card' }
            ],
            'Financial': [
                { text: 'Show my fee status', query: 'Show my fee status' }
            ],
            'Attendance': [
                { text: 'Show my attendance', query: 'Show my attendance' }
            ],
            'Analytics': [
                { text: 'Compare with class average', query: 'Compare with class average' }
            ],
            'Navigation': [
                { text: 'Help me navigate', query: 'Help me navigate' }
            ]
        },
        admin: {
            'Academic': [
                { text: 'Search student records', query: 'Search student records' }
            ],
            'Financial': [
                { text: 'Show fee collection statistics', query: 'Show fee collection statistics' },
                { text: 'Show pending payments', query: 'Show pending payments' }
            ],
            'Attendance': [
                { text: 'List attendance defaulters', query: 'List attendance defaulters' }
            ],
            'Analytics': [
                { text: 'Show top performer', query: 'Show top performer' },
                { text: 'Generate analytics report', query: 'Generate analytics report' }
            ],
            'Navigation': [
                { text: 'Help me navigate', query: 'Help me navigate' }
            ]
        }
    };

    window.renderGroupedSuggestions = function (container, inputField, formEl) {
        if (!container) return;
        container.innerHTML = "";
        
        const role = window.userRole || 'student';
        const data = suggestionsData[role] || suggestionsData.student;
        
        Object.keys(data).forEach(category => {
            const items = data[category];
            if (!items || items.length === 0) return;
            
            const groupDiv = document.createElement("div");
            groupDiv.className = "suggestion-group";
            
            const titleDiv = document.createElement("div");
            titleDiv.className = "suggestion-group-title";
            titleDiv.innerText = category;
            groupDiv.appendChild(titleDiv);
            
            const wrapperDiv = document.createElement("div");
            wrapperDiv.className = "suggestion-chips-wrapper";
            
            items.forEach(item => {
                const chipBtn = document.createElement("button");
                chipBtn.type = "button";
                chipBtn.className = "suggestion-chip";
                chipBtn.innerText = item.text;
                
                chipBtn.addEventListener("click", function() {
                    if (inputField) {
                        inputField.value = item.query;
                        if (formEl) {
                            formEl.dispatchEvent(new Event("submit"));
                        }
                    }
                });
                
                wrapperDiv.appendChild(chipBtn);
            });
            
            groupDiv.appendChild(wrapperDiv);
            container.appendChild(groupDiv);
        });
    };

    // Toggle Chat window open/close
    if (chatbotBubbleBtn && chatbotWindow) {
        chatbotBubbleBtn.addEventListener("click", function() {
            chatbotWindow.classList.toggle("d-none");
            scrollToBottom();
            if (!chatbotWindow.classList.contains("d-none")) {
                chatbotInput.focus();
            }
        });
    }

    if (chatbotCloseBtn && chatbotWindow) {
        chatbotCloseBtn.addEventListener("click", function() {
            chatbotWindow.classList.add("d-none");
        });
    }

    // Scroll chat window to bottom
    function scrollToBottom() {
        if (chatbotMessages) {
            chatbotMessages.scrollTop = chatbotMessages.scrollHeight;
        }
    }

    // Append Message helper
    function appendMessage(text, isUser = false) {
        const msgDiv = document.createElement("div");
        msgDiv.className = `message ${isUser ? 'user-message' : 'bot-message'}`;
        
        // Simple markdown parsing helper for bold, italics, code, and links
        let formattedText = text
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/`/g, '`') // keep simple backticks inside code formatting or direct replacement
            .replace(/`(.*?)`/g, '<code class="bg-dark bg-opacity-25 px-1 py-0.5 rounded font-monospace" style="font-size:0.85em; color: inherit;">$1</code>')
            .replace(/\[(.*?)\]\((.*?)\)/g, '<a href="$2" class="text-primary fw-bold" style="text-decoration:none;">$1</a>');
            
        msgDiv.innerHTML = formattedText.replace(/\n/g, '<br>');
        chatbotMessages.appendChild(msgDiv);
        scrollToBottom();
    }

    // Append typing indicator
    function showTypingIndicator() {
        const typingDiv = document.createElement("div");
        typingDiv.className = "typing-indicator message bot-message";
        typingDiv.id = "chatbotTyping";
        typingDiv.innerHTML = `
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
        `;
        chatbotMessages.appendChild(typingDiv);
        scrollToBottom();
    }

    function removeTypingIndicator() {
        const typingDiv = document.getElementById("chatbotTyping");
        if (typingDiv) {
            typingDiv.remove();
        }
    }

    // Form submit listener
    if (chatbotForm) {
        chatbotForm.addEventListener("submit", function(e) {
            e.preventDefault();
            const message = chatbotInput.value.trim();
            if (!message) return;

            // Clear input and append user message
            chatbotInput.value = "";
            appendMessage(message, true);

            // Show typing indicator
            showTypingIndicator();

            // Send query to endpoint
            fetch('/chatbot/query', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ message: message })
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error("Chatbot service failure");
                }
                return response.json();
            })
            .then(data => {
                removeTypingIndicator();
                appendMessage(data.response || "No response received.");
            })
            .catch(error => {
                removeTypingIndicator();
                appendMessage("❌ Sorry, I had trouble connecting to the campus assistant service. Please check your network connection.");
            });
        });
    }

    // Render suggestions for the floating chatbot widget on load
    const chatbotSuggestionsContainer = document.getElementById("chatbotSuggestionsContainer");
    if (chatbotSuggestionsContainer) {
        renderGroupedSuggestions(chatbotSuggestionsContainer, chatbotInput, chatbotForm);
    }
});
