export const CATALOGO = 'https://www.timaran.co/envases';
const WHATSAPP = '573021174571';

/** Enlace de WhatsApp con el envase y el color ya escritos. */
export function enlaceCotizar(envase: string, color: string, ml?: number) {
  const nombre = envase.replace(/^envase\s+/i, ''); // evita "el envase Envase 01"
  return `https://wa.me/${WHATSAPP}?text=${encodeURIComponent(`Quiero cotizar el envase ${nombre}${ml ? ` de ${ml} ml` : ''}, color ${color}.`)}`;
}
