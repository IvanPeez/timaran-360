const numero = (mm: number) => (mm / 10).toLocaleString('es', { maximumFractionDigits: 1 });
export const cm = (...mm: number[]) => `${mm.map(numero).join(' × ')} cm`;
