// Hardwares page: open a robot's detail card when its tile is clicked.
// Cards are <dialog> elements rendered by hooks/platforms.py. The URL hash
// follows the open card (e.g. #unitree-g1), so a card can be linked to
// directly, and search results for a robot open its card.

(function () {
  function cardFor(id) {
    var target = id && document.getElementById(id);
    return target ? target.closest("dialog.platform-dialog") : null;
  }

  function openCard(id, setHash) {
    var dialog = cardFor(id);
    if (!dialog || dialog.open) return;
    dialog.showModal();
    if (!setHash) return;
    var hash = "#" + id;
    history.replaceState(history.state, "", hash);
    // Material's navigation.tracking rewrites the hash ~250ms after a scroll. If the
    // page scrolled just before this click, put the card's hash back once it has.
    setTimeout(function () {
      if (dialog.open && location.hash !== hash) history.replaceState(history.state, "", hash);
    }, 400);
  }

  document.addEventListener("click", function (event) {
    var trigger = event.target.closest("[data-platform]");
    if (trigger) {
      openCard(trigger.dataset.platform, true);
    } else if (event.target.matches("dialog.platform-dialog")) {
      // A click on the backdrop lands on the <dialog> element itself
      event.target.close();
    }
  });

  // Drop the hash when a card closes. "close" doesn't bubble, so use capture.
  document.addEventListener("close", function (event) {
    var dialog = event.target;
    if (dialog.matches("dialog.platform-dialog") && cardFor(location.hash.slice(1)) === dialog) {
      history.replaceState(history.state, "", location.pathname + location.search);
    }
  }, true);

  function openFromHash() {
    openCard(location.hash.slice(1), false);
  }

  window.addEventListener("hashchange", openFromHash);
  // Material's instant navigation swaps pages without reloading; document$ emits on each one
  if (window.document$) window.document$.subscribe(openFromHash);
  else document.addEventListener("DOMContentLoaded", openFromHash);
})();
