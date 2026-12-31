import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const hex = z.string().regex(/^#[0-9a-f]{6}$/i);

// Un archivo por envase. Medidas y colores los escribe scripts/42_preparar_web.py;
// nombre, enlace, orden y muestra se editan a mano.
const envases = defineCollection({
  loader: glob({ pattern: '*.json', base: './src/content/envases' }),
  schema: z.object({
    nombre: z.string(),
    enlace: z.string().regex(/^[a-z0-9]+(-[a-z0-9]+)*$/).describe('referencia en la direccion y en el QR (nombre-capacidad). No cambiarla despues de imprimir'),
    orden: z.number(),
    capacidad_ml: z.number().optional(),
    medidas_mm: z.object({
      alto: z.number(), ancho: z.number(), fondo: z.number(),
      alto_sin_tapa: z.number().optional().describe('si esta, la tapa se quita y se pone con un boton, y hay un <color>_sin-tapa.glb'),
      tapa: z.number().optional(), boquilla: z.number().optional(), panel_ancho: z.number().optional(), panel_alto: z.number().optional(), // no todos los envases tienen tapa, boquilla a la vista o panel
    }),
    textura_intacta: z.boolean().optional().describe('vidrio liso: el archivo de iPhone lleva su textura sin reducir tonos, para que no salga moteado'),
    colores: z.array(z.object({
      id: z.string(),
      nombre: z.string(),
      muestra: z.tuple([hex, hex, hex]).describe('tapa (o boquilla), parte alta y parte baja del vidrio'),
      exposicion: z.number().optional().describe('luz del visor para este color; 1 si falta'),
    })).min(1),
  }),
});

export const collections = { envases };
