document.addEventListener('DOMContentLoaded', () => {
    const slider = document.getElementById('fatigueSlider');
    const valueDisplay = document.getElementById('fatigueValue');
    const textDisplay = document.getElementById('fatigueText');
    const form = document.getElementById('coachForm');
    const submitBtn = document.getElementById('submitBtn');
    const loader = document.getElementById('loader');
    const fatigueIndicator = document.querySelector('.fatigue-indicator');

    // Add CSS rule dynamically for the thumb color
    const styleSheet = document.createElement("style");
    // Standard and vendor prefixes for custom thumb border color
    styleSheet.innerText = `
        #fatigueSlider::-webkit-slider-thumb { border-color: var(--current-fatigue-color, var(--primary)) !important; }
        #fatigueSlider::-moz-range-thumb { border-color: var(--current-fatigue-color, var(--primary)) !important; }
    `;
    document.head.appendChild(styleSheet);

    // Mettre à jour l'UI en fonction du slider
    const updateFatigueUI = (value) => {
        valueDisplay.textContent = value;
        
        let moodText = '';
        let color = '';
        let percentage = (value - 1) * (100 / 9); // Calcule le pourcentage pour le gradient

        if (value <= 3) {
            moodText = 'Plein d\'énergie ⚡';
            color = 'var(--level-low)'; 
        } else if (value <= 6) {
            moodText = 'Équilibré(e) ⚖️';
            color = 'var(--level-mid)';
        } else {
            moodText = 'Épuisé(e) 🔋';
            color = 'var(--level-high)';
        }

        textDisplay.textContent = moodText;
        valueDisplay.style.color = `var(${color})`;
        
        // Use the CSS custom properties holding the actual colors
        const actualColor = getComputedStyle(document.documentElement).getPropertyValue(color.replace('var(', '').replace(')', '')).trim();
        
        slider.style.background = `linear-gradient(to right, ${actualColor} ${percentage}%, #e2e8f0 ${percentage}%)`;
        fatigueIndicator.style.borderColor = actualColor;
        
        // Update slider thumb border dynamically
        document.documentElement.style.setProperty('--current-fatigue-color', actualColor);
    };

    // Initiale
    updateFatigueUI(slider.value);

    // À chaque mouvement du slider
    slider.addEventListener('input', (e) => {
        updateFatigueUI(e.target.value);
    });

    // Lors de la soumission du formulaire
    form.addEventListener('submit', (e) => {
        submitBtn.style.display = 'none';
        loader.classList.add('active');
        
        // Cacher la réponse précédente s'il y en a une pour faire de la place
        const resultCard = document.getElementById('resultCard');
        if (resultCard) {
            resultCard.style.opacity = '0.5';
            setTimeout(() => {
                 resultCard.style.display = 'none';
            }, 300);
        }
    });

    // Parse Markdown if the result exists
    const rawContent = document.getElementById('rawContent');
    const parsedContent = document.getElementById('parsedContent');
    
    if (rawContent && parsedContent && typeof marked !== 'undefined') {
        const txt = rawContent.innerHTML.trim();
        
        // Decode HTML entities that flask might have added safely
        const decoded = document.createElement('textarea');
        decoded.innerHTML = txt;
        
        // Configure marked to be safe and format nicely
        marked.setOptions({
            breaks: true,
            gfm: true
        });
        
        parsedContent.innerHTML = marked.parse(decoded.value);
    } else if (rawContent && parsedContent) {
        // Fallback si marked.js ne charge pas
        parsedContent.innerHTML = '<pre style="white-space: pre-wrap; font-family: inherit;">' + rawContent.innerHTML + '</pre>';
    }
});
