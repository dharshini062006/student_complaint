(() => {
  const date = document.getElementById('today-date');
  if (date) date.textContent = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(new Date());

  document.querySelectorAll('[data-toggle-password]').forEach(button => {
    button.addEventListener('click', () => {
      const input = document.getElementById(button.dataset.togglePassword);
      if (!input) return;
      const reveal = input.type === 'password';
      input.type = reveal ? 'text' : 'password';
      button.textContent = reveal ? 'Hide' : 'Show';
      button.setAttribute('aria-pressed', String(reveal));
    });
  });

  document.querySelectorAll('[data-char-count]').forEach(field => {
    const output = document.querySelector('[data-char-output]');
    const update = () => { if (output) output.textContent = field.value.length; };
    field.addEventListener('input', update);
    update();
  });

  document.querySelectorAll('[data-table-search]').forEach(input => {
    const table = document.getElementById(input.dataset.tableSearch);
    if (!table) return;
    const rows = Array.from(table.querySelectorAll('tbody tr'));
    const empty = table.parentElement.querySelector('.no-results');
    input.addEventListener('input', () => {
      const term = input.value.trim().toLocaleLowerCase();
      let visible = 0;
      rows.forEach(row => {
        const match = row.textContent.toLocaleLowerCase().includes(term);
        row.hidden = !match;
        if (match) visible++;
      });
      if (empty) empty.hidden = visible !== 0;
      table.hidden = visible === 0;
    });
  });

  document.querySelectorAll('.flash-close').forEach(button => {
    button.addEventListener('click', () => button.closest('.flash').remove());
  });
})();
