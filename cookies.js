(function () {
  const LS_KEY = 'cookieConsent'; // uložíme "accepted" alebo "rejected"
  const banner = document.getElementById('cookie-banner');
  const btnAccept = document.getElementById('cookie-accept');
  const btnDecline = document.getElementById('cookie-decline');
  const moreLink = document.getElementById('cookie-more');

  // zobraziť banner len ak ešte nemáme voľbu
  const saved = localStorage.getItem(LS_KEY);
  if (!saved) {
    banner.style.display = 'block';
    // presun fokusu pre klávesnicu
    btnAccept.focus();
  } else {
    applyConsent(saved);
  }

  btnAccept?.addEventListener('click', () => {
    localStorage.setItem(LS_KEY, 'accepted');
    banner.style.display = 'none';
    applyConsent('accepted');
  });

  btnDecline?.addEventListener('click', () => {
    localStorage.setItem(LS_KEY, 'rejected');
    banner.style.display = 'none';
    applyConsent('rejected');
  });

  moreLink?.addEventListener('click', (e) => {
    e.preventDefault();
    alert('Sem môže ísť link na stránku so zásadami používania cookies / ochrany súkromia.');
  });

  // sem pripoj skripty, ktoré sa majú spúšťať len po súhlase (napr. analytika)
  function applyConsent(state) {
    if (state === 'accepted') {
      // PRÍKLAD: načítanie analytiky až po súhlase
      // loadScript('https://example.com/analytics.js');

      // ak chceš, aby sa tvoj visits counter (ak používa cookies) spúšťal len po súhlase,
      // zavolaj tu jeho inicializáciu:
      // initVisitsCounter();
    } else {
      // odmietnuté – nič nenačítavaj, nič neukladaj okrem localStorage s voľbou
    }
  }

  // helper pre dynamické načítanie skriptov
  function loadScript(src) {
    const s = document.createElement('script');
    s.src = src;
    s.async = true;
    document.head.appendChild(s);
  }

  // PRÍPAD: ak používaš počítadlo návštev bez cookies (len request), môže bežať aj bez súhlasu.
  // Ak ho chceš spúšťať len so súhlasom, presuň jeho kód do applyConsent('accepted').
})();