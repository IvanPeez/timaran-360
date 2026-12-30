import { crearNube, type Mensaje } from './nube';
let recibir: ((m: Mensaje) => void) | undefined;
addEventListener('message', ({ data }: MessageEvent<Mensaje>) => {
  if (data.t === 'inicio' && data.lienzo) recibir = crearNube(data.lienzo, (que) => postMessage(que));
  recibir?.(data);
});
