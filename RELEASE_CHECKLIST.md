# Checklist de publicación en GitHub

- [x] Confirmar el nombre de usuario GitHub definitivo: `cgonzalezhi`.
- [x] Crear el repositorio `potts-geopolitics-ai` y mantenerlo **privado durante la revisión editorial**.
- [x] Elegir licencia: MIT para código; CC BY 4.0 para datos/documentación.
- [x] Añadir la URL final del repositorio a `README.md` y `CITATION.cff`.
- [x] Ejecutar `python verify_article_artifacts.py` y comprobar `PASS`.
- [x] Preparar la release `v1.0.0` como **Draft** con inmutabilidad de releases activada.
- [ ] Sincronizar en `main` este paquete corregido definitivo.
- [ ] Sustituir el asset del borrador de release por el ZIP corregido definitivo.
- [ ] Dar acceso editorial solo a las personas autorizadas, si lo solicita la revista.
- [ ] Publicar la release `v1.0.0` únicamente cuando exista autorización editorial para hacer público el repositorio.
- [ ] Sustituir en el anexo del manuscrito la referencia al ZIP histórico por la URL del repositorio/release cuando corresponda.
- [ ] Opcional: enlazar la release con Zenodo y añadir el DOI al artículo y `CITATION.cff`.
