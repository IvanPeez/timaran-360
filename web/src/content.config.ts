import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const hex = z.string().regex(/^#[0-9a-f]{6}$/i);

// Un archivo por envase. Medidas y colores los escribe scripts/42_preparar_web.py;
// nombre, orden, muestra y escena se editan a mano.
const envases = defineCollection({
  loader: glob({ pattern: '*.json', base: './src/content/envases' }),
  schema: z.object({
    nombre: z.string(),
    orden: z.number(),
    medidas_mm: z.object({
      alto: z.number(), ancho: z.number(), fondo: z.number(),
      tapa: z.number(), panel_ancho: z.number(), panel_alto: z.number(),
    }),
    colores: z.array(z.object({
      id: z.string(),
      nombre: z.string(),
      muestra: z.tuple([hex, hex, hex]).describe('tapa, parte alta y parte baja del vidrio'),
      escena: z.tuple([hex, hex]).describe('luz detras del envase y piso'),
    })).min(1),
  }),
});

export const collections = { envases };
