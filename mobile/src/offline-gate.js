// A local display alias is required only for the bundled offline games.
// This is not a security boundary or web authentication. Legacy pairing is ignored.
(() => {
  function enforce(){
    let storage;try { storage=window.localStorage; } catch {}
    if(!globalThis.PlayBedLocalProfile.readProfile(storage)){
      document.documentElement.style.visibility='hidden';
      const match=/^\/games\/([a-z0-9][a-z0-9-]{0,127})\.html$/.exec(location.pathname);
      location.replace('../index.html?pseudo=1'+(match?'&game='+encodeURIComponent(match[1]):''));
    }
  }
  enforce();addEventListener('pageshow',enforce);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)enforce();});
})();
