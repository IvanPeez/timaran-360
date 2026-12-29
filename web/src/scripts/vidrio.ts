/** Refraccion del borde, como una lente. Solo Chromium de escritorio admite filtros SVG
 *  dentro de backdrop-filter; en los demas queda el vidrio de CSS, que ya es legible. */
const BANDA = 26, FUERZA = 56; // px de borde que desvia la luz, y cuanto la desvia

function mapa(w: number, h: number, r: number) {
  const lienzo = document.createElement('canvas'); lienzo.width = w; lienzo.height = h;
  const ctx = lienzo.getContext('2d')!, img = ctx.createImageData(w, h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    // Distancia al borde de un rectangulo redondeado, y direccion hacia afuera.
    const px = x + .5 - w / 2, py = y + .5 - h / 2;
    const qx = Math.abs(px) - w / 2 + r, qy = Math.abs(py) - h / 2 + r;
    let nx = 0, ny = 0, d: number;
    if (qx > 0 && qy > 0) { const l = Math.hypot(qx, qy); d = r - l; nx = qx / l; ny = qy / l; }
    else if (qx > qy) { d = r - qx; nx = 1; } else { d = r - qy; ny = 1; }
    const f = d < BANDA ? (1 - Math.max(d, 0) / BANDA) ** 2 : 0, i = (y * w + x) * 4;
    img.data[i] = 128 - Math.sign(px) * nx * f * 127; // el borde muestra lo que hay mas adentro
    img.data[i + 1] = 128 - Math.sign(py) * ny * f * 127;
    img.data[i + 2] = 128; img.data[i + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
  return lienzo.toDataURL();
}

export function iniciarVidrio(app: HTMLElement) {
  const marcas = (navigator as { userAgentData?: { brands: { brand: string }[] } }).userAgentData?.brands ?? [];
  if (!marcas.some((m) => m.brand === 'Chromium')) return;
  if (!matchMedia('(hover: hover) and (pointer: fine)').matches) return;
  if (matchMedia('(prefers-reduced-transparency: reduce), (prefers-contrast: more)').matches) return;

  const defs = document.createElement('div');
  defs.setAttribute('aria-hidden', 'true'); defs.style.cssText = 'position:absolute;width:0;height:0;overflow:hidden';
  app.append(defs);
  app.querySelectorAll<HTMLElement>('.vidrio').forEach((el, n) => {
    const hueco = defs.appendChild(document.createElement('div'));
    let previo = '', version = 0;
    new ResizeObserver(() => {
      const w = el.offsetWidth, h = el.offsetHeight, clave = `${w}x${h}`;
      if (!w || !h || clave === previo) return;
      previo = clave;
      const r = Math.min(parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0, w / 2, h / 2);
      const radio = getComputedStyle(el).borderTopLeftRadius.endsWith('%') ? Math.min(w, h) / 2 : r;
      const id = `lente-${n}-${version++}`; // un id nuevo obliga a repintar
      hueco.innerHTML = `<svg width="0" height="0"><filter id="${id}" x="0" y="0" width="${w}" height="${h}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">
        <feImage href="${mapa(w, h, radio)}" x="0" y="0" width="${w}" height="${h}" preserveAspectRatio="none" result="mapa"/>
        <feDisplacementMap in="SourceGraphic" in2="mapa" scale="${FUERZA}" xChannelSelector="R" yChannelSelector="G"/></filter></svg>`;
      el.style.backdropFilter = `blur(6px) url(#${id}) blur(3px) saturate(1.7)`;
    }).observe(el);
  });
}
