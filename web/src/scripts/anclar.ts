/** AR de Android (WebXR): el envase se pone en el punto de la mesa al que apunta el celular y queda sujeto con un ancla.
 *  Por su cuenta, el visor lo deja a un metro de la camara, solo corrige la altura y no usa anclas: por eso resbalaba al caminar.
 *  Se apoya en partes internas de model-viewer 4.4 (ARRenderer). Si cambian, no se toca nada y el visor sigue a su manera. */
interface V { x: number; y: number; z: number; copy(v: V): V; clone(): V; distanceTo(v: V): number }
interface Ancla { anchorSpace: unknown; delete(): void }
interface Golpe { createAnchor?(): Promise<Ancla> }
interface Fuente { cancel(): void }
interface Cuadro {
  getHitTestResults(f: Fuente): Golpe[]; getPose(espacio: unknown, base: unknown): { transform: { position: V } } | null | undefined;
  createAnchor?(donde: unknown, espacio: unknown): Promise<Ancla>; trackedAnchors?: Set<Ancla>;
  getViewerPose?(base: unknown): { emulatedPosition: boolean } | null | undefined;
}
interface Sesion { requestReferenceSpace(t: string): Promise<unknown>; requestHitTestSource(o: unknown): Promise<Fuente> }
interface Motor {
  xrMode: string; currentSession: Sesion | null; initialHitSource: Fuente | null; goalPosition: V;
  isTranslating: boolean; isTwoHandInteraction: boolean; placementBox: { show: boolean } | null;
  presentedScene: { scenePivot: { position: V; visible: boolean }; getCamera(): { position: V } } | null;
  threeRenderer: { xr: { getReferenceSpace(): unknown } };
  moveToFloor(c: Cuadro): void; getHitPoint(g: Golpe): V | null; dispatchEvent(e: unknown): void;
}

const RAYOS = [0, 8, 16]; // grados hacia abajo desde el centro de la pantalla: con la mesa casi de canto, el centro ve la pared
const MEMORIA = 24;      // ultimos cuadros que se comparan
const CUADROS = 10;      // de ellos, cuantos deben ver la misma altura. Un cuadro malo no reinicia la cuenta
const IGUAL = .02;       // m. Cuanto puede variar la altura entre esos cuadros
const ROCE = .004;       // m. Menos que esto no se corrige la altura
const CAIDA = .3;        // m. Mas que esto no es la misma mesa
const CERCA = 1;         // m. Una mesa queda a menos. El telefono a veces ve antes el piso, a traves de ella: ahi el envase parece de otro tamano
const LEJOS = 1.5;       // m. Lo mas que se acepta, pasada la espera; mas alla se pide acercarse
const PACIENCIA = 5000;  // ms
const RECORRIDO = .05;   // m. El telefono necesita moverse un poco para calcular bien las distancias
const REVISION = 20000;  // ms. Tras colocarlo, tiempo en que aun puede pasar a la mesa si se habia posado detras

const rayo = (x: number, y: number, z: number, dy: number, dz: number) =>
  new (window as unknown as { XRRay: new (o: object, d: object) => unknown }).XRRay({ x, y, z, w: 1 }, { x: 0, y: dy, z: dz, w: 0 });

export function anclarEnMesa(visor: HTMLElement) {
  let clave: symbol | undefined; // vive en una clase superior del visor
  for (let o: object | null = visor; o && !clave; o = Object.getPrototypeOf(o)) clave = Object.getOwnPropertySymbols(o).find((s) => s.description === 'renderer');
  const motor = clave && (visor as unknown as Record<symbol, { arRenderer?: Motor }>)[clave]?.arRenderer;
  if (!motor || typeof motor.moveToFloor !== 'function' || typeof motor.getHitPoint !== 'function' || !motor.goalPosition) return false;
  const propio = motor.moveToFloor.bind(motor);
  let sesion: Sesion | null = null, fuentes: Fuente[] = [], apoyo: Fuente | null = null, pedido = 0, ancla: Ancla | null = null, previa: V | null = null;
  let puesto = false, vistas: number[] = [], bases: number[] = [], inicio = 0, desde: V | null = null, recorrido = 0, medido = 0, arrastraba = false, sinCentro = false;

  const sujetar = (promesa: Promise<Ancla> | undefined, de: Sesion) => {
    promesa?.then((a) => {
      if (sesion !== de) return a.delete();
      ancla?.delete(); ancla = a; previa = null;
      visor.dispatchEvent(new CustomEvent('ar-ancla', { detail: { ancla: true } }));
    }).catch(() => visor.dispatchEvent(new CustomEvent('ar-ancla', { detail: { ancla: false } })));
  };
  const empezar = (s: Sesion) => {
    sesion = s; apoyo = ancla = previa = desde = null; fuentes = []; vistas = []; bases = []; pedido++; puesto = arrastraba = sinCentro = false; recorrido = 0; inicio = performance.now();
    s.requestReferenceSpace('viewer').then((space) => Promise.all(RAYOS.map((g) => s.requestHitTestSource({ space, offsetRay: rayo(0, 0, 0, -Math.sin(g * Math.PI / 180), -Math.cos(g * Math.PI / 180)) }))))
      .then((f) => { if (sesion === s) fuentes = f; else f.forEach((q) => q.cancel()); }).catch(() => { sinCentro = true; });
  };
  const soltarRayos = () => { fuentes.forEach((f) => f.cancel()); fuentes = []; vistas = []; };
  /** Rayo vertical que pasa por el envase: dice a que altura esta la mesa bajo el, aunque el telefono la corrija despues. */
  const buscarApoyo = (s: Sesion, space: unknown) => {
    const { x, y, z } = motor.goalPosition, este = ++pedido;
    apoyo?.cancel(); apoyo = null; bases = [];
    s.requestHitTestSource({ space, offsetRay: rayo(x, y + CAIDA, z, -1, 0) })
      .then((f) => { if (sesion === s && este === pedido) apoyo = f; else f.cancel(); }).catch(() => { /* sin el, queda a la altura del primer calculo */ });
  };
  /** Lee la altura en varios cuadros y responde si ya se repite lo suficiente. */
  const repite = (lista: number[], y: number, margen: number) => {
    lista.push(y); if (lista.length > MEMORIA) lista.shift();
    return lista.filter((v) => Math.abs(v - y) < margen).length >= CUADROS;
  };

  const avisar = (detail: object) => visor.dispatchEvent(new CustomEvent('ar-ancla', { detail }));
  const colocar = (golpe: Golpe, punto: V, ojo: V, s: Sesion, base: unknown) => {
    const pivote = motor.presentedScene!.scenePivot;
    motor.goalPosition.copy(punto); pivote.position.copy(punto); pivote.position.y += .03; // baja y se apoya: asi el visor pone la sombra
    previa = null; ancla?.delete(); ancla = null;
    sujetar(golpe.createAnchor?.(), s); buscarApoyo(s, base);
    avisar({ distancia: +punto.distanceTo(ojo).toFixed(2), bajoCamara: +(ojo.y - punto.y).toFixed(2), recorrido: +recorrido.toFixed(2), segundos: Math.round((performance.now() - inicio) / 1000), cambio: puesto });
  };
  /** Se poso detras de una superficie que el telefono descubrio despues (el piso visto a traves de la mesa). */
  const detras = (punto: V, ojo: V) => {
    const g = motor.goalPosition;
    if (punto.y - g.y < .05 || ojo.y - g.y < .05) return false;
    const f = (ojo.y - punto.y) / (ojo.y - g.y); // donde la linea del ojo al envase cruza esa superficie
    return f > 0 && Math.hypot(ojo.x + (g.x - ojo.x) * f - punto.x, ojo.z + (g.z - ojo.z) * f - punto.z) < .3;
  };

  motor.moveToFloor = (cuadro) => {
    const s = motor.currentSession, escena = motor.presentedScene;
    if (!s || !escena || motor.xrMode !== 'screen-space') return propio(cuadro); // lentes: el visor tiene su propia forma
    if (s !== sesion) empezar(s);
    if (sinCentro) { escena.scenePivot.visible = true; return propio(cuadro); }
    motor.initialHitSource?.cancel(); motor.initialHitSource = null;
    const pivote = escena.scenePivot, base = motor.threeRenderer.xr.getReferenceSpace(), ojo = escena.getCamera().position, pasado = performance.now() - inicio;
    let golpe: Golpe | null = null, punto: V | null = null; // de lo que ven los rayos, la superficie mas alta: la mesa antes que el piso
    for (const f of fuentes) {
      const g = cuadro.getHitTestResults(f)[0], p = g && motor.getHitPoint(g)?.clone(); // el visor reutiliza ese vector
      if (p && p.y < ojo.y - .05 && (!punto || p.y > punto.y + IGUAL)) { golpe = g; punto = p; }
    }
    const adivina = !!cuadro.getViewerPose?.(base)?.emulatedPosition; // el telefono solo supone donde esta: las distancias no sirven
    const estable = (vale: boolean) => !!punto && vale && !adivina && repite(vistas, punto.y, IGUAL);

    if (!puesto) {
      pivote.visible = false; // hasta encontrar la mesa no se muestra: flotando parece pegado a la camara
      if (motor.placementBox) motor.placementBox.show = false;
      desde ??= ojo.clone(); recorrido = Math.max(recorrido, desde.distanceTo(ojo));
      const lejos = punto ? punto.distanceTo(ojo) : Infinity;
      if (!estable(lejos <= (pasado < PACIENCIA ? CERCA : LEJOS)) || (recorrido < RECORRIDO && pasado < PACIENCIA)) return;
      colocar(golpe!, punto!, ojo, s, base);
      pivote.visible = puesto = true; vistas = []; inicio = performance.now();
      motor.dispatchEvent({ type: 'status', status: 'object-placed' });
      return;
    }

    if (pasado - medido > 250 || pasado < medido) { medido = pasado; visor.dispatchEvent(new CustomEvent('ar-distancia', { detail: { metros: pivote.position.distanceTo(ojo), adivina } })); }
    const arrastra = motor.isTranslating || motor.isTwoHandInteraction;
    if (fuentes.length && (arrastra || pasado > REVISION)) soltarRayos(); // ya lo movieron, o ya paso el tiempo: no se toca mas
    if (arrastra) { arrastraba = true; previa = null; return; }
    if (estable(!!punto && detras(punto, ojo))) { colocar(golpe!, punto!, ojo, s, base); vistas = []; return; }
    if (arrastraba) { // lo soltaron en otro sitio: ancla nueva ahi
      arrastraba = false;
      const { x, y, z } = motor.goalPosition;
      sujetar(cuadro.createAnchor?.(new (window as unknown as { XRRigidTransform: new (p: object) => unknown }).XRRigidTransform({ x, y, z }), base), s);
      buscarApoyo(s, base);
    }
    if (apoyo && !adivina) {
      const alturas = cuadro.getHitTestResults(apoyo).map((g) => motor.getHitPoint(g)?.y).filter((y): y is number => y !== undefined);
      const mesa = alturas.length ? Math.max(...alturas) : NaN, salto = mesa - motor.goalPosition.y;
      if (Math.abs(salto) < CAIDA && repite(bases, mesa, IGUAL / 2) && Math.abs(salto) > ROCE) {
        motor.goalPosition.y = mesa; bases = []; avisar({ apoyo: +(salto * 1000).toFixed(0) }); // el visor lo lleva suave, con su sombra
      }
    }
    if (!ancla || (cuadro.trackedAnchors && !cuadro.trackedAnchors.has(ancla))) return;
    const p = cuadro.getPose(ancla.anchorSpace, base)?.transform.position;
    if (!p) return;
    if (previa) for (const e of ['x', 'y', 'z'] as const) { // lo que el telefono corrigio de su mapa, el envase lo sigue
      const d = p[e] - previa[e]; motor.goalPosition[e] += d; pivote.position[e] += d;
    }
    previa = { x: p.x, y: p.y, z: p.z } as V;
  };
  visor.addEventListener('ar-status', (e) => {
    if ((e as CustomEvent<{ status: string }>).detail.status !== 'not-presenting' || !sesion) return;
    sesion = apoyo = ancla = previa = null; fuentes = []; pedido++; // la sesion ya termino: sus anclas se borran con ella
    const esc = Object.getOwnPropertySymbols(visor).find((q) => q.description === 'scene');
    const pivote = esc && (visor as unknown as Record<symbol, { scenePivot?: { visible: boolean } }>)[esc]?.scenePivot;
    if (pivote) pivote.visible = true;
  });
  return true;
}
