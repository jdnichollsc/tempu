// Commands from a stream controller, delivered as tempu-deck://<command> by the native host.
// The host only forwards names in its own list; none of them carries text or parameters.
const deckStep = 16; // four bars of 4/4
function deckVoice(store) {
  const fields = { vOffset: 'value', vLead: 'value', vClick: 'checked' };
  if (store) {
    const kept = {};
    for (const id in fields) kept[id] = $(id)[fields[id]];
    localStorage.deckVoice = JSON.stringify(kept);
    return;
  }
  let kept = { vClick: true };
  try {
    kept = { ...kept, ...JSON.parse(localStorage.deckVoice || '{}') };
  } catch {}
  for (const id in fields) if (id in kept) $(id)[fields[id]] = kept[id];
}
function deckCommand(id) {
  const dialog = $('modal');
  const recorder = dialog.open && $('vCommit');
  if (id === 'record') {
    if (recorder) {
      if (recorder.disabled) return 'busy';
      deckVoice(true);
      recorder.click();
      return 'record:' + recorder.textContent.trim();
    }
    if (dialog.open || dictation) return 'blocked';
    if (playing) $('play').click();
    $('recordVoice').click();
    if (!$('vCommit')) return 'blocked';
    deckVoice(false);
    return 'panel';
  }
  if (id === 'discard' && dialog.open) {
    // While a take is running the close button is disabled, so a take is never lost here.
    if ($('close').disabled) return 'blocked';
    $('close').click();
    return 'closed';
  }
  if (dialog.open) return 'blocked';
  if (id === 'dictate') {
    if (dictation) endDictation(false);
    else $('dictate').click();
    return 'dictate';
  }
  if (dictation) return 'blocked';
  if (id === 'back4' || id === 'next4') {
    const at = Math.floor(head / deckStep + 1e-6) * deckStep;
    const back = head - at > 1 ? at : at - deckStep;
    seek(id === 'next4' ? at + deckStep : back);
    toast('Bar ' + (Math.floor(head / 4) + 1), 1200);
    return 'bar:' + (Math.floor(head / 4) + 1);
  }
  if (id === 'mixer') {
    $(view === 'mix' ? 'arrange' : 'mix').click();
    return 'view:' + view;
  }
  if (id === 'recover') {
    recoverTake();
    return 'recover';
  }
  const button = {
    play: 'play', start: 'rewind', loop: 'cycle', undo: 'undo', redo: 'redo',
    keep: 'keep', discard: 'discard', compare: 'ab', send: 'send',
    save: 'save', export: 'export',
  }[id];
  if (!button) return 'unknown';
  if (!$(button) || $(button).disabled) {
    toast('Nothing to ' + id + ' right now.', 1500);
    return 'unavailable';
  }
  $(button).click();
  return id;
}
