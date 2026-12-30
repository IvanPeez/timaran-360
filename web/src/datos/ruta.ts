/** Direccion dentro del sitio. En GitHub Pages la pagina vive en una subcarpeta. */
export const RAIZ = import.meta.env.BASE_URL.replace(/\/?$/, '/');
export const enlaceEnvase = (enlace: string, color?: string) => `${RAIZ}envase/${enlace}/${color ? `?color=${color}` : ''}`;
