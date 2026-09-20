# Potts-inspired geopolitical dynamics and machine learning

Reproducibility repository for the manuscript **“Simulación de dinámicas geopolíticas con un modelo inspirado en Potts y aprendizaje automático”**, by **Carmelo González García** (Universidad Europea Miguel de Cervantes, GIE SIMIA).

**ORCID:** https://orcid.org/0009-0006-0996-1715  
**Personal research site:** https://alejandria.ddns.net/  
**Repository:** https://github.com/cgonzalezphy/potts-geopolitics-ai

## Scope

This repository contains the source code, data, trained model and verification manifests used by the manuscript. The model is an **abstract computational laboratory inspired by Potts dynamics**. It is not calibrated to real conflicts and its machine-learning component is a surrogate of the simulator, not a predictor of real geopolitical events. Illustrative scenarios use only abstract color-state configurations; no country, organization or historical conflict is assigned to a model state in this publication package.

The manuscript distinguishes two controlled analyses:

1. **200 paired simulations**: both branches contain the Rojo–Azul coalition and differ only in intracoalition redistribution.
2. **500 paired simulations**: a control without coalition is compared with a branch in which the Rojo–Azul coalition is activated under sampled policy parameters; these 500 paired observations are used to train and internally validate Random Forest surrogate models.

## Repository map

```text
config.py
core/                                  Potts-inspired state, interactions, metrics and territory
simulacion/                            simulation engine
casos_practicos.py                     abstract illustrative scenarios from Section 5
app.py                                 optional Gradio interface using only abstract scenarios
ia_coaliciones/contrafactual_original/ authoritative 200-pair experiment artifacts
migraciones/005_*.py                   generation of the 500-pair publication dataset
migraciones/006_*.py                   training and repeated cross-validation
ia_coaliciones/datos/                  publication dataset (500 pairs)
ia_coaliciones/modelos/                trained Random Forest artifact
ia_coaliciones/resultados/             CV metrics, manifests and recorded environment
resultados/escenario_principal/         illustrative trajectory used in the manuscript
archive/                               reconstructions explicitly NOT used to support Table 3
docs/                                  article-to-file map and reproducibility audit
```

## Verified manuscript results

### 200-pair redistribution experiment

The authoritative files are:

- `ia_coaliciones/contrafactual_original/experimentos.py`
- `ia_coaliciones/contrafactual_original/contrafactual_redistribucion.csv`
- `ia_coaliciones/contrafactual_original/contrafactual_redistribucion_resumen.json`

Key manuscript values recovered from those artifacts:

- mean effect on Azul: **+16.3144 pp**
- bootstrap 95% interval for Azul mean: **[+15.624, +16.98004] pp**
- mean effect on Rojo: **−18.2328 pp**
- mean effect on Verde: **+1.9184 pp**
- mean effect on Rojo + Azul: **−1.9184 pp**
- coalition integer-count outcomes: **77 improve, 96 worsen, 27 tie** = **38.5%, 48.0%, 13.5%**
- winner changes: **15/200 = 7.5%**
- exact Azul extinctions: **0 in both branches**

The historical JSON summary is retained unchanged. Its floating-point sign frequencies are not the published coalition sign frequencies; the manuscript uses reconstructed integer cell counts to eliminate numerical-residue ties. See `docs/REPRODUCIBILITY_AUDIT.md`.

### 500-pair machine-learning experiment

The publication dataset was generated with:

```bash
python migraciones/005_generar_dataset_publicable_v2.py --pares 500 --semilla-maestra 20260714
```

The dataset contains **500 paired observations (1,000 simulations)**. Redistribution is sampled once per pair and is active in **380/500** pairs.

The model is trained by:

```bash
python migraciones/006_entrenar_ia_publicable_v2.py
```

The recorded Random Forest configuration is 500 trees, `max_features="sqrt"`, `min_samples_leaf=2`, base seed 2026, with 5-fold cross-validation repeated 10 times. Manuscript internal-validation values are stored in `ia_coaliciones/resultados/metricas_rf_coaliciones_publicable_v2_500.json`.

## Environment

Historical training environment recorded by the manuscript:

- Python **3.12.12**
- NumPy **2.5.1**
- pandas **2.3.3**
- scikit-learn **1.9.0**
- joblib **1.5.3** (recorded in the model manifest)

For convenience, `requirements.txt` is a portable minimal specification. The complete historical environment capture remains unchanged in `ia_coaliciones/resultados/requirements_ia_publicable_v2_500.txt`; some entries contain Conda build paths because it is an archival freeze rather than a portable requirements file. `entorno/versiones_clave.txt` is a separate historical capture (Matplotlib 3.10.9); the machine-learning freeze and portable requirements record Matplotlib 3.11.0. These records are preserved as distinct environment captures.

## Verify the manuscript artifacts

Without rerunning the stochastic simulations or retraining the model:

```bash
python verify_article_artifacts.py
```

This checks the key SHA-256 identities and recalculates the principal manuscript counts/statistics from the archived artifacts.

## Full regeneration

Regeneration should be performed in a **working copy**. The 500-pair generation and training scripts stop if their output files already exist: copying the repository alone is insufficient. In that working copy, move the three dataset outputs and/or the eight training outputs listed in `PROTOCOLO_REPRODUCCION.md` into a separate backup folder before running the corresponding command. Preserve the untouched archived package. The 200-pair and illustrative-scenario programs do not provide the same overwrite protection; use a distinct output directory. A newly trained model under a different software environment is a new fit and should not be treated as byte-identical to the archived model.

See `PROTOCOLO_REPRODUCCION.md` for the reproduction levels and commands.

## Integrity

`SHA256SUMS.txt` contains SHA-256 digests for this curated publication package. The original experiment-specific manifests are also preserved next to the 200-pair and 500-pair artifacts.

## Citation and release

`CITATION.cff` uses the canonical repository URL, https://github.com/cgonzalezphy/potts-geopolitics-ai. The package is intended for release `v1.0.0`. In the repository snapshot supplied for the 20 September 2026 audit, the repository was private and the release was a draft; the live permissions, tag target and release settings were not independently verified. A release title does not establish that the matching Git tag has been published.

Before citing a public release, synchronize the reviewed package with the repository, associate tag `v1.0.0` with that exact commit, attach the matching ZIP, and verify access using the final release URL. A draft asset URL containing `untagged-` is provisional. Release immutability must be checked in GitHub settings; it is not implied by the version name. Public access and release publication are decisions for the author; the editorial email supplied for this audit does not require prior permission to publish the code. If restricted access is retained, provide the supplementary package directly or arrange appropriate repository access. A published release can optionally be archived in Zenodo to obtain a DOI.

## License

Source code is released under the **MIT License** (`LICENSE`). Datasets, documentation, figures and non-code research artifacts are released under **CC BY 4.0** unless otherwise noted (`LICENSE-DATA-DOCS.md`).
