/* Pestanas de plataforma del catalogo (2026-09-27, tercera plataforma
   2026-11-17): JetBrains IDEs | VS Code | Atlassian. Cada pestana es un
   enlace real a la pagina de su plataforma (/catalog/, /catalog/vscode/,
   /catalog/atlassian/, 2026-12-06): sin JavaScript, o en una pagina sin el
   panel de esa pestana, el enlace navega. En /catalog/ con JavaScript se
   muestra un solo panel y la URL pasa a la ruta de la pestana (la misma
   pagina que se abre al recargar), conservando los demas parametros.
   Siguen funcionando los enlaces viejos: ?platform=vscode / ?platform=atlassian
   y los anclas #vsxSection/#vscode y #atlassianSection/#atlassian. */
(function () {
  var tabs = Array.prototype.slice.call(document.querySelectorAll('.platform-tab[role="tab"]'));
  if (!tabs.length) return;

  var names = tabs.map(function (tab) { return tab.getAttribute('data-platform'); });

  function panelOf(tab) { return document.getElementById(tab.getAttribute('aria-controls')); }

  function tabOf(name) {
    for (var i = 0; i < tabs.length; i++) if (tabs[i].getAttribute('data-platform') === name) return tabs[i];
    return null;
  }

  function select(name, updateUrl) {
    tabs.forEach(function (tab) {
      var on = tab.getAttribute('data-platform') === name;
      tab.setAttribute('aria-selected', on ? 'true' : 'false');
      tab.tabIndex = on ? 0 : -1;
      var panel = panelOf(tab);
      if (panel) panel.hidden = !on;
    });
    if (!updateUrl) return;
    try {
      var url = new URL(location.href);
      var target = new URL(tabOf(name).getAttribute('href'), location.href);
      url.searchParams.delete('platform');
      history.replaceState(null, '', target.pathname + url.search);
    } catch (e) { /* sin History API: la pestana igual cambia */ }
  }

  var params = new URLSearchParams(location.search);
  var fromParam = params.get('platform');
  var fromHash = location.hash === '#vsxSection' || location.hash === '#vscode' ? 'vscode' :
    location.hash === '#atlassianSection' || location.hash === '#atlassian' ? 'atlassian' : null;
  var wanted = (fromParam && names.indexOf(fromParam) !== -1) ? fromParam : fromHash;
  select((wanted && names.indexOf(wanted) !== -1) ? wanted : 'jetbrains', false);

  tabs.forEach(function (tab, i) {
    tab.addEventListener('click', function (e) {
      if (!panelOf(tab)) return; // sin panel en esta pagina: el enlace navega a la pagina de la plataforma
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.button === 1) return; // abrir en otra pestana
      e.preventDefault();
      select(tab.getAttribute('data-platform'), true);
    });
    tab.addEventListener('keydown', function (e) {
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      e.preventDefault();
      var next = tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
      next.focus();
      select(next.getAttribute('data-platform'), true);
    });
  });
})();
