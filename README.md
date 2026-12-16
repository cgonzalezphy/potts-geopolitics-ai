# Potts-inspired geopolitical dynamics and machine learning

Reproducibility package for **“Simulación de dinámicas geopolíticas con un modelo inspirado en Potts y aprendizaje automático”**, by Carmelo González García, Universidad Europea Miguel de Cervantes, GIE SIMIA.

Published in *Geoconflicts & Intelligence*, vol. IV, no. 4 (December 2026), pp. 260–282.  
[Read the article in Spanish (PDF, page 262)](https://geoconflictsandintelligence.com/wp-content/uploads/2026/11/Revista-GI-Vol-IV-Num-4.pdf#page=262)

Repository: https://github.com/cgonzalezphy/potts-geopolitics-ai  
Package version: **v1.0.0**  
ORCID: https://orcid.org/0009-0006-0996-1715

## Scope

The package contains the simulator, the two experimental datasets, the archived Random Forest model, the manuscript figures and the instructions and manifests needed to reproduce them. Illustrative territories are abstract grids whose states are identified by colors. No country or historical conflict is assigned to a state.

The two experiments answer different questions:

- **200 pairs:** both branches have the Rojo–Azul coalition; only one applies redistribution.
- **500 pairs:** a control without coalition is compared with activation of the Rojo–Azul coalition under sampled policy parameters. Each pair supplies one observation for the surrogate model.

The findings describe this simulator. They do not establish predictive validity for real geopolitical events.

## Files

| Manuscript material | Location |
| --- | --- |
| Simulator and interactions | `config.py`, `core/`, `simulacion/simulador.py` |
| Abstract scenarios and interface | `casos_practicos.py`, `app.py` |
| Figures 1–2 and their trajectory | `reproducir_escenario_principal.py`, `resultados/escenario_principal/` |
| Table 3 and authoritative 200 pairs | `ia_coaliciones/contrafactual_original/` |
| Figure 3 | `reproducir_figura3.py`, `resultados/figura3_redistribucion.png` |
| 500-pair generation and training | `migraciones/005_generar_dataset_publicable_v2.py`, `migraciones/006_entrenar_ia_publicable_v2.py` |
| Dataset, archived model and CV outputs | `ia_coaliciones/datos/`, `ia_coaliciones/modelos/`, `ia_coaliciones/resultados/` |
| Table 6 demonstration | `app_ia_comparacion.py` |
| Reproduction commands | `PROTOCOLO_REPRODUCCION.md` |
| Execution evidence and article-to-file map | `docs/` |

## Environment and execution

The archived training environment records Python 3.12.12, NumPy 2.5.1, pandas 2.3.3, scikit-learn 1.9.0 and joblib 1.5.3. Install the pinned dependencies in a dedicated environment:

```bash
python -m pip install -r requirements.txt
```

`environment.yml` also specifies the recorded Python version. The complete historical freeze is retained at `ia_coaliciones/resultados/requirements_ia_publicable_v2_500.txt`. It includes Conda build paths and is an archival record, not a portable installation command.

For a quick check of stored identities and principal manuscript statistics:

```bash
python verify_article_artifacts.py
```

This quick check does not rerun simulations or train models. For full execution, follow `PROTOCOLO_REPRODUCCION.md` in a working copy. The dataset and training scripts refuse to overwrite existing outputs; the protocol identifies the files to move aside in that copy. Preserve the archived model when making a new fit.

## Historical records

The original experiment-specific manifests, data, source scripts and model are preserved byte for byte. Some historical records call the 200-pair result “Table 5”; this is **Table 3** in the final manuscript. Their coalition improvement frequency of 42% was based on floating-point signs. The manuscript uses integer cell counts: **77 improvements, 96 losses and 27 ties**, giving **38.5%, 48% and 13.5%**. The unchanged original summary is retained for traceability.

The original 200-pair manifest also mentions reconstruction scripts 007 and 008. Those scripts are outside this minimal package and do not support Table 3. The training log's historical “PILOTO V1” heading does not change the identity of its `publicable_v2_500` artifacts.

`SHA256SUMS.txt` covers every file in this package except itself. The fresh execution report is `docs/REPRODUCIBILITY_AUDIT.md`, with numerical evidence in `docs/verification_20260920.json`.

## Access and licensing

The repository URL identifies the project; access depends on repository permissions and release publication. The complete ZIP can be supplied directly for review. Version v1.0.0 does not by itself imply public availability.

Source code: MIT (`LICENSE`). Data, documentation, figures and other research artifacts: CC BY 4.0 (`LICENSE-DATA-DOCS.md`). Citation metadata is in `CITATION.cff`.
