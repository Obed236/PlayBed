// Local entitlement only: not a server credential and never used for scores.
(() => {
  function enforce(){
    let account;try { account=JSON.parse(localStorage.getItem('pb-mobile:account')); } catch {}
    const valid=account && /^@[a-z0-9_]{3,18}$/.test(account.handle) && Number.isFinite(account.expiresAt) && account.expiresAt>Date.now() && account.expiresAt<=Date.now()+7*86400000;
    if(!valid) { document.documentElement.style.visibility='hidden'; location.replace('../index.html?connexion=1'); }
  }
  enforce();addEventListener('pageshow',enforce);document.addEventListener('visibilitychange',()=>{if(!document.hidden)enforce();});setInterval(enforce,60000);
})();
