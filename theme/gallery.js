/* Tiny vanilla JS: sortable + filterable tables, copy buttons. No dependencies. */
(function () {
  function val(td) {
    if (td.dataset.v !== undefined) return td.dataset.v;
    return td.textContent.trim();
  }
  function numeric(s) {
    var n = parseFloat(String(s).replace(/[$,%\s]/g, '').replace(/,/g, ''));
    return isNaN(n) ? null : n;
  }
  document.querySelectorAll('[data-dt]').forEach(function (box) {
    var table = box.querySelector('table'), body = table.tBodies[0];
    var rows = Array.prototype.slice.call(body.rows);
    rows.forEach(function (r, i) { r._i = i; });
    var q = box.querySelector('.dt-q'), sels = box.querySelectorAll('.dt-f'), cnt = box.querySelector('.dt-n');
    function filter() {
      var term = q ? q.value.toLowerCase() : '', shown = 0;
      rows.forEach(function (r) {
        var ok = !term || r.textContent.toLowerCase().indexOf(term) > -1;
        sels.forEach(function (s) {
          if (s.value && r.cells[+s.dataset.col].textContent.trim() !== s.value) ok = false;
        });
        r.hidden = !ok;
        if (ok) shown++;
      });
      if (cnt) cnt.textContent = shown + ' of ' + rows.length + ' rows';
    }
    if (q) q.addEventListener('input', filter);
    sels.forEach(function (s) { s.addEventListener('change', filter); });
    function sort(th) {
      var col = th.cellIndex, dir = th.getAttribute('aria-sort') === 'ascending' ? 'descending' : th.getAttribute('aria-sort') === 'descending' ? 'none' : 'ascending';
      table.querySelectorAll('th').forEach(function (h) { h.removeAttribute('aria-sort'); });
      if (dir !== 'none') th.setAttribute('aria-sort', dir);
      var allNum = rows.every(function (r) { var v = val(r.cells[col]); return v === '' || v === '—' || numeric(v) !== null; });
      var sorted = rows.slice().sort(function (a, b) {
        if (dir === 'none') return a._i - b._i;
        var x = val(a.cells[col]), y = val(b.cells[col]), c;
        if (allNum) { x = numeric(x); y = numeric(y); c = (x === null ? -Infinity : x) - (y === null ? -Infinity : y); }
        else c = x.localeCompare(y, undefined, { numeric: true, sensitivity: 'base' });
        return dir === 'descending' ? -c : c;
      });
      sorted.forEach(function (r) { body.appendChild(r); });
    }
    table.querySelectorAll('th[data-s]').forEach(function (th) {
      th.addEventListener('click', function () { sort(th); });
      th.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); sort(th); } });
    });
    filter();
  });
  document.querySelectorAll('.code .copy').forEach(function (b) {
    b.addEventListener('click', function () {
      var t = b.closest('.code').querySelector('code').textContent;
      (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () {
        b.textContent = 'Copied'; setTimeout(function () { b.textContent = 'Copy'; }, 1500);
      }, function () { b.textContent = 'Press Ctrl+C'; });
    });
  });
})();
