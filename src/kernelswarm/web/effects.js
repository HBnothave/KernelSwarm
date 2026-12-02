/* Pointer effects are decorative; all controls keep their native hit areas. */
(() => {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const fine = matchMedia('(hover: hover) and (pointer: fine)');
  const toggle = document.getElementById('motion-toggle');
  let enabled = localStorage.getItem('ks-motion') !== 'off';
  let frame = 0, point = null;
  const hero = document.querySelector('.task-input');
  function sync() {
    const on = enabled && !reduced.matches;
    document.documentElement.classList.toggle('motion-off', !on);
    toggle.setAttribute('aria-pressed', String(on));
    toggle.textContent = on ? '动效 · 开' : '动效 · 关';
    if (!on) hero.classList.remove('is-lit');
  }
  toggle.addEventListener('click', () => {
    enabled = !enabled;
    localStorage.setItem('ks-motion', enabled ? 'on' : 'off');
    sync();
  });
  reduced.addEventListener('change', sync);
  hero.addEventListener('pointermove', e => {
    if (!enabled || reduced.matches || !fine.matches) return;
    point = {x: e.clientX, y: e.clientY};
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      const r = hero.getBoundingClientRect();
      hero.style.setProperty('--light-x', `${point.x-r.left}px`);
      hero.style.setProperty('--light-y', `${point.y-r.top}px`);
      hero.classList.add('is-lit');
    });
  });
  hero.addEventListener('pointerleave', () => {
    cancelAnimationFrame(frame); frame = 0;
    hero.classList.remove('is-lit');
  });
  document.addEventListener('click', e => {
    if (!enabled || reduced.matches) return;
    const button = e.target.closest('button.primary, button.secondary, button.nav');
    if (!button || button.disabled) return;
    button.querySelectorAll('.click-ripple').forEach(x => x.remove());
    const r = button.getBoundingClientRect(), dot = document.createElement('span');
    const size = Math.max(r.width, r.height) * .6;
    dot.className = 'click-ripple'; dot.setAttribute('aria-hidden', 'true');
    dot.style.width = dot.style.height = `${size}px`;
    dot.style.left = `${(e.detail ? e.clientX-r.left : r.width/2)-size/2}px`;
    dot.style.top = `${(e.detail ? e.clientY-r.top : r.height/2)-size/2}px`;
    button.append(dot);
    dot.addEventListener('animationend', () => dot.remove(), {once:true});
    setTimeout(() => dot.remove(), 700);
  });
  sync();
})();
