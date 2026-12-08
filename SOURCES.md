# Fuentes

Fecha de consulta de todas las fuentes: 25 de noviembre de 2026.

## Normas (límites en `data/raw/normas/`, columna `source_id`)

Los valores se transcribieron de copias del texto de LeyChile (Biblioteca del Congreso Nacional) alojadas en sitios públicos, porque el sitio de LeyChile no estaba accesible desde el entorno de trabajo. **Antes de publicar, contrastar cada CSV con LeyChile.**

| source_id | Archivo | Norma | Texto consultado | Texto oficial |
|---|---|---|---|---|
| DS90 | `ds90_tabla1.csv`, `ds90_tabla4.csv` | DS 90/2000 MINSEGPRES, norma de emisión de residuos líquidos a aguas marinas y continentales superficiales (D.O. 07-03-2001) | Copia LeyChile impresa el 09-08-2018: https://faolex.fao.org/docs/pdf/chi28651.pdf | https://www.bcn.cl/leychile/navegar?idNorma=182637 |
| DS609 | `ds609_tabla4.csv` | DS 609/1998 MOP, norma de emisión de riles a sistemas de alcantarillado (D.O. 20-07-1998), modificado por DS 3592/2000 y DS 601/2004 | Copia LeyChile (Id Norma 121486) generada el 18-10-2018: https://faolex.fao.org/docs/pdf/chi21602.pdf | https://www.bcn.cl/leychile/navegar?idNorma=121486 |
| DS46 | `ds46_tabla1.csv`, `ds46_tabla2.csv` | DS 46/2002 MINSEGPRES, norma de emisión de residuos líquidos a aguas subterráneas (D.O. 17-01-2003) | Copia LeyChile (Id Norma 206883) generada el 30-04-2019, alojada por el MMA: https://vu.mma.gob.cl/manuals/riles/D.S._N_46_2002_MINSEGPRES.pdf | https://www.bcn.cl/leychile/navegar?idNorma=206883 |

**Norma en revisión:** el MMA publicó en 2026 un documento "NE RILES aprobado por CMSyCC" (https://mma.gob.cl/wp-content/uploads/2026/02/NE-RILES-aprobado-por-CMSyCC.pdf), que corresponde a la revisión de la norma de emisión de residuos líquidos. No se revisó su contenido ni su estado de publicación. Si ya está vigente, las tablas del DS 90 de este repo pueden estar desactualizadas.

## Diseño de MBBR

- Bengtson, H. H. *Biological Wastewater Treatment II – MBBR Processes*. Curso C04-045, CED Engineering. https://www.cedengineering.com/userfiles/C04-045%20-%20Biological%20Wastewater%20Treatment%20II%20-%20MBBR%20Processes%20-%20US.pdf. Ejemplos 1 a 5 usados en la validación; ecuaciones de geometría, ajuste de eficiencia y corrección de temperatura.
- Ødegaard, H. (1999). The Moving Bed Biofilm Reactor. En *Water Environmental Engineering and Reuse of Water*, Hokkaido Press, 250–305. (Citado vía Bengtson.)
- Ødegaard, H. (2006). Innovations in wastewater treatment: the moving bed biofilm process. *Water Science and Technology* 53(9), 17–33. (Verificar DOI antes de publicar.)
- Metcalf & Eddy / AECOM (2014). *Wastewater Engineering: Treatment and Resource Recovery*, 5ª ed. McGraw-Hill. Cap. 5 (aireación) y cap. 9 (MBBR, ec. 9-48 y fig. 9-25). Solo se citan ecuaciones; no se reproduce texto.
- Salvetti, R., Azzellino, A., Canziani, R., Bonomo, L. (2006). Effects of temperature on tertiary nitrification in moving-bed biofilm reactors. *Water Research* 40. Citado vía Bengtson para θ = 1,058 y 1,098; **verificar volumen, páginas y DOI antes de publicar**.

## Caracterización del afluente (supuestos S1–S5 y S12)

Consultadas el 7 de diciembre de 2026.

- DS 594/1999 MINSAL, reglamento sobre condiciones sanitarias y ambientales básicas en los lugares de trabajo, arts. 14 y 15 (dotación mínima en faenas y campamentos). Texto actualizado: https://www.ist.cl/wp-content/uploads/2016/08/DECRETO-SUPREMO-594-ACTUALIZADO-2019.pdf · oficial: https://www.bcn.cl/leychile/navegar?idNorma=167766
- NCh 1105:2019, Ingeniería sanitaria – Alcantarillado de aguas residuales – Diseño y cálculo de redes. Cláusulas 6.4.1 (coeficiente de recuperación) y 6.6.1.1 (caudal máximo horario). Copia consultada: https://studylib.es/doc/9090240/nch-1105-2019-ingenieria-sanitaria-alcan. Solo se cita el número de cláusula.
- Ministerio de Desarrollo Económico de Colombia (2000). RAS 2000, Título E, tabla E.2.6 (aportes per cápita). https://minvivienda.gov.co/sites/default/files/documentos/010710_ras_titulo_e_.pdf
- von Sperling, M. (2007). *Wastewater Characteristics, Treatment and Disposal*. IWA Publishing, acceso abierto (CC BY-NC-ND): https://library.oapen.org/handle/20.500.12657/31053. Tabla 2.5 (consumo per cápita) y sec. 2.1.2.4 (coeficiente de retorno).

## Oxígeno

- Benson, B. B., Krause, D. (1984). The concentration and isotopic fractionation of oxygen dissolved in freshwater and seawater in equilibrium with the atmosphere. *Limnology and Oceanography* 29(3), 620–632. https://doi.org/10.4319/lo.1984.29.3.0620 (ecuación usada en Standard Methods 4500-O).

## Control estadístico

- Montgomery, D. C. *Introduction to Statistical Quality Control*, cap. 6 (cartas para individuos) y cap. 8 (capacidad de proceso). Constantes d2 = 1,128 y D4 = 3,267 para n = 2.
- Western Electric Company (1956). *Statistical Quality Control Handbook* (reglas de sensibilidad).

## Datos

No se usan datos de ninguna planta real. Las series de efluente del módulo SPC son sintéticas (función `mbbr.spc.serie_sintetica`, semilla fija) y están rotuladas como tales.
