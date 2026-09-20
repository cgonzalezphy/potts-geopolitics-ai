# Comprobaciones antes de compartir la versión de reproducción

Comprobación documental del paquete del 20 de septiembre de 2026. Los estados remotos no están certificados por este archivo.

- [x] URL canónica en README y CITATION: `https://github.com/cgonzalezphy/potts-geopolitics-ai`.
- [x] Licencias identificadas: MIT para código; CC BY 4.0 para datos/documentación y demás artefactos indicados.
- [x] Datos, código histórico y modelo conservados sin modificación en esta revisión documental.
- [x] Instrucciones de regeneración completadas para las tres salidas del dataset y las ocho del entrenamiento.
- [ ] Sincronizar los archivos revisados con `main` y registrar el commit resultante.
- [ ] Comprobar que la etiqueta real `v1.0.0` apunta a ese commit; el título de la release por sí solo no lo acredita.
- [ ] Sustituir el asset del borrador por el ZIP revisado y cotejar su SHA-256 con el archivo local.
- [ ] Comprobar `SHA256SUMS.txt` y ejecutar `python verify_article_artifacts.py` en la copia que se vaya a publicar.
- [ ] Elegir acceso público o acceso editorial restringido. Un repositorio privado y una release Draft no son una descarga pública.
- [ ] Si se decide publicar, comprobar primero la configuración de inmutabilidad y después publicar la release. No citar el enlace provisional `untagged-*`.
- [ ] Probar el enlace final sin la sesión del propietario, o con la cuenta receptora si se mantiene acceso restringido.
- [ ] Remitir a la revista el Word con el anexo actualizado y un medio de acceso efectivo al material.
- [ ] Opcional: archivar la release publicada en Zenodo y añadir su DOI a la citación.

El correo editorial facilitado no exige una autorización previa para publicar el código. Mantener el repositorio privado durante la revisión es una decisión del autor, no una condición deducible de ese correo.
