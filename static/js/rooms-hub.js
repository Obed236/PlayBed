(() => {
  'use strict';
  const root = document.querySelector('.rooms-hub');
  if (!root) return;
  const forms = [...root.querySelectorAll('[data-create]')];
  const buttons = [...root.querySelectorAll('[data-pick]')];
  const join = root.querySelector('#hub-join');
  const picker = root.querySelector('#hub-join-game');
  const code = root.querySelector('#hub-code');
  const error = root.querySelector('#hub-error');
  const showError = message => {
    error.hidden = !message;
    error.textContent = message || '';
    if (message) error.scrollIntoView({block:'nearest'});
  };
  const modeButtons = [...root.querySelectorAll('[data-hub-mode]')];
  const createPanel = root.querySelector('#creer-salon');
  const joinPanel = root.querySelector('#rejoindre-salon');
  const selectMode = mode => {
    modeButtons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.hubMode === mode)));
    createPanel.hidden = mode === 'join';
    joinPanel.hidden = mode !== 'join';
    showError('');
  };
  modeButtons.forEach(button => button.addEventListener('click', () => selectMode(button.dataset.hubMode)));
  selectMode(new URLSearchParams(location.search).get('action') === 'join' ? 'join' : 'create');
  buttons.forEach(button => button.addEventListener('click', () => {
    buttons.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    forms.forEach(form => form.hidden = form.dataset.create !== button.dataset.pick);
    showError('');
  }));
  const partyMode = root.querySelector('#hub-party-mode');
  const partyForm = partyMode.closest('form');
  const refreshParty = () => {
    const classroom = partyMode.value === 'class';
    partyForm.action = classroom ? partyMode.dataset.classAction : partyMode.dataset.screenAction;
    const game = partyForm.querySelector('select[name=game]');
    [...game.options].forEach(option => { option.disabled = classroom && option.dataset.classroom !== 'true'; });
    if (!game.selectedOptions[0] || game.selectedOptions[0].disabled) game.value = [...game.options].find(option => !option.disabled).value;
    const age = root.querySelector('#hub-party-age');
    age.hidden = !classroom;
    age.querySelector('input').disabled = !classroom;
    partyForm.querySelector('[name=vue]').disabled = !classroom;
    partyForm.querySelector('[name=content_mode]').disabled = !classroom;
    root.querySelector('#hub-party-hint').textContent = classroom ? 'De 2 à 25 joueurs, capitaine compris. Le jeu reste en attente avant le lancement. Ton âge exact n’est pas enregistré.' : 'Jusqu’à 25 participants, hors hôte. Le minimum dépend du jeu.';
  };
  const joinPartyMode = root.querySelector('#hub-join-party-mode');
  const refreshJoin = () => {
    const option = picker.selectedOptions[0];
    const isParty = option.value === 'party';
    const isPartyClass = isParty && joinPartyMode.value === 'class';
    root.querySelector('#hub-join-party-choice').hidden = !isParty;
    joinPartyMode.disabled = !isParty;
    join.querySelector('[name=vue]').disabled = !isPartyClass;
    join.action = isPartyClass ? joinPartyMode.dataset.classAction : option.dataset.action;
    const isAV = option.value === 'action-verite' || isPartyClass;
    const numeric = isAV || option.value === 'ludo' || Boolean(option.dataset.api);
    const age = root.querySelector('#hub-join-age');
    age.hidden = !isAV;
    age.querySelector('input').disabled = !isAV;
    // Ludo accepts old alphanumeric invitations as well as new 5-digit codes.
    code.inputMode = numeric && option.value !== 'ludo' ? 'numeric' : 'text';
    code.maxLength = option.value === 'ludo' ? 8 : isAV ? 4 : numeric ? 5 : 6;
    code.pattern = option.value === 'ludo' ? '[0-9]{5}|[A-HJ-NP-Z2-9a-hj-np-z]{8}' : isAV ? '[0-9]{4}' : numeric ? '[0-9]{5}' : '[A-Za-z2-9]{6}';
    code.placeholder = isAV ? '0000' : numeric ? '00000' : 'ABC234';
    root.querySelector('#hub-code-hint').textContent = option.value === 'ludo' ? '5 chiffres (ou ancien code de 8 caractères).' : isAV ? '4 chiffres.' : numeric ? '5 chiffres.' : '6 caractères.';
  };
  const preselected = new URLSearchParams(location.search).get('jeu');
  const matching = buttons.find(button => button.dataset.pick === preselected);
  if (matching) { matching.click(); picker.value = preselected; }
  if (new URLSearchParams(location.search).get('mode') === 'classe' && preselected === 'party') {
    partyMode.value = 'class'; joinPartyMode.value = 'class';
  }
  partyMode.addEventListener('change', refreshParty);
  picker.addEventListener('change', refreshJoin);
  joinPartyMode.addEventListener('change', refreshJoin);
  refreshParty(); refreshJoin();
  async function submit(event, form, game, adapter, isJoin) {
    const api = adapter.api;
    if (!api) return;
    event.preventDefault();
    const button = form.querySelector('[type=submit]');
    if (button.disabled) return;
    button.disabled = true;
    showError('');
    try {
      const fields = new FormData(form);
        const body = isJoin ? {action:'join',code:String(fields.get('code')).trim().toUpperCase(),name:fields.get('name')} : {action:'create',mode:'online',name:fields.get('name')};
        if (!isJoin && fields.has('capacity')) body.capacity=Number(fields.get('capacity'));
        const response = await fetch(api,{method:'POST',headers:{'Content-Type':'application/json',[adapter.header]:adapter.token},body:JSON.stringify(body),cache:'no-store'});
        let result = {};
        try { result = await response.json(); } catch (_) {}
        if (response.status === 401 && result.login_url) {
          const login = new URL(result.login_url, location.origin);
          if (login.origin === location.origin && ['/compte','/compte/invite'].includes(login.pathname)) {
            login.searchParams.set('next', location.pathname + location.search);
            location.assign(login.href);
            return;
          }
        }
        if (!response.ok) throw new Error(result.error || (response.status===404 ? 'Vérifie le code du salon.' : 'Impossible de rejoindre ou créer ce salon.'));
        const target = new URL(form.action, location.origin);
        target.searchParams.set(adapter.resume,'1');
        location.assign(target.href);

    } catch (e) { showError(e.message || 'Connexion momentanément indisponible.'); }
    finally {button.disabled=false;}
  }
  forms.forEach(form => form.addEventListener('submit',event=>submit(event,form,form.dataset.create,form.dataset,false)));
  join.addEventListener('submit',event=>submit(event,join,picker.value,picker.selectedOptions[0].dataset,true));
})();
