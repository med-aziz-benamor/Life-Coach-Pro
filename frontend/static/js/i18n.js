// Internationalization (i18n) System
class I18n {
    constructor() {
        this.currentLanguage = this.getStoredLanguage() || 'en';
        this.translations = {};
        this.rtlLanguages = ['ar'];
        this.init();
    }

    async init() {
        await this.loadTranslations(this.currentLanguage);
        this.applyLanguage(this.currentLanguage);
        
        document.addEventListener('DOMContentLoaded', () => {
            this.setupLanguageSwitcher();
            this.translatePage();
        });
    }

    getStoredLanguage() {
        return localStorage.getItem('language');
    }

    async loadTranslations(lang) {
        try {
            const response = await fetch(`/static/translations/${lang}.json`);
            if (!response.ok) throw new Error(`Translation file not found: ${lang}.json`);
            this.translations = await response.json();
        } catch (error) {
            console.error('Error loading translations:', error);
            // Fallback to English
            if (lang !== 'en') {
                await this.loadTranslations('en');
            }
        }
    }

    async changeLanguage(lang) {
        if (lang === this.currentLanguage) return;
        
        await this.loadTranslations(lang);
        this.applyLanguage(lang);
        this.translatePage();
        this.showLanguageNotification(lang);
    }

    applyLanguage(lang) {
        this.currentLanguage = lang;
        localStorage.setItem('language', lang);
        
        // Set HTML lang and dir attributes
        document.documentElement.setAttribute('lang', lang);
        
        // Handle RTL languages
        if (this.rtlLanguages.includes(lang)) {
            document.documentElement.setAttribute('dir', 'rtl');
            document.body.classList.add('rtl');
        } else {
            document.documentElement.setAttribute('dir', 'ltr');
            document.body.classList.remove('rtl');
        }
    }

    translatePage() {
        // Translate elements with data-i18n attribute
        document.querySelectorAll('[data-i18n]').forEach(element => {
            const key = element.getAttribute('data-i18n');
            const translation = this.getTranslation(key);
            
            if (translation) {
                if (element.tagName === 'INPUT' || element.tagName === 'TEXTAREA') {
                    element.placeholder = translation;
                } else {
                    element.textContent = translation;
                }
            }
        });

        // Translate elements with data-i18n-placeholder
        document.querySelectorAll('[data-i18n-placeholder]').forEach(element => {
            const key = element.getAttribute('data-i18n-placeholder');
            const translation = this.getTranslation(key);
            if (translation) {
                element.placeholder = translation;
            }
        });

        // Translate elements with data-i18n-title
        document.querySelectorAll('[data-i18n-title]').forEach(element => {
            const key = element.getAttribute('data-i18n-title');
            const translation = this.getTranslation(key);
            if (translation) {
                element.title = translation;
            }
        });
    }

    getTranslation(key) {
        const keys = key.split('.');
        let value = this.translations;
        
        for (const k of keys) {
            if (value && typeof value === 'object' && k in value) {
                value = value[k];
            } else {
                return null;
            }
        }
        
        return value;
    }

    setupLanguageSwitcher() {
        const languageBtn = document.querySelector('.language-btn');
        const languageDropdown = document.querySelector('.language-dropdown');
        const languageOptions = document.querySelectorAll('.language-option');

        if (!languageBtn || !languageDropdown) return;

        // Toggle dropdown
        languageBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            languageDropdown.classList.toggle('active');
        });

        // Close dropdown when clicking outside
        document.addEventListener('click', () => {
            languageDropdown.classList.remove('active');
        });

        // Handle language selection
        languageOptions.forEach(option => {
            option.addEventListener('click', async (e) => {
                e.stopPropagation();
                const lang = option.getAttribute('data-lang');
                
                // Update active state
                languageOptions.forEach(opt => opt.classList.remove('active'));
                option.classList.add('active');
                
                // Update button text
                const langText = option.querySelector('.lang-name').textContent;
                const flag = option.querySelector('.flag').textContent;
                languageBtn.querySelector('.current-lang').textContent = langText;
                languageBtn.querySelector('.flag').textContent = flag;
                
                // Change language
                await this.changeLanguage(lang);
                
                // Close dropdown
                languageDropdown.classList.remove('active');
            });
        });

        // Set initial active language
        const currentOption = document.querySelector(`.language-option[data-lang="${this.currentLanguage}"]`);
        if (currentOption) {
            currentOption.classList.add('active');
            const langText = currentOption.querySelector('.lang-name').textContent;
            const flag = currentOption.querySelector('.flag').textContent;
            if (languageBtn.querySelector('.current-lang')) {
                languageBtn.querySelector('.current-lang').textContent = langText;
                languageBtn.querySelector('.flag').textContent = flag;
            }
        }
    }

    showLanguageNotification(lang) {
        const langNames = {
            'en': 'English',
            'fr': 'Français',
            'ar': 'العربية'
        };
        
        const message = `🌍 Language changed to ${langNames[lang]}`;
        
        if (window.NotificationManager) {
            window.NotificationManager.show(message, 'success');
        }
    }

    // Helper method to translate a specific key programmatically
    t(key) {
        return this.getTranslation(key) || key;
    }
}

// Initialize i18n
window.i18n = new I18n();
