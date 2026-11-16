# Subir EP2 al mismo GitHub, en dos partes

La pauta pide un repositorio completo y participación equitativa, pero no fija un número de commits por integrante. Este reparto permite que cada uno revise y publique su área desde su propia cuenta. El historial de EP1 se conserva.

## 1 Maximiliano: código funcional y entorno

Desde la carpeta actual, en la rama `main`:

```powershell
Set-Location -LiteralPath 'C:\Users\maxim\Documents\Proyectos\CorePulse-IA'
git status
git branch --show-current
git pull --ff-only origin main
git add -- .gitignore .github core tools scripts examples knowledge requirements.txt pyproject.toml
git diff --cached --stat
git commit -m "EP2: integrar agente LangGraph, herramientas y memoria semantica"
git push origin main
```

Esto sube el código y las dependencias. Deja para Tomás las pruebas nuevas, la documentación, la evidencia y los entregables. El repositorio queda completo cuando se publica también la segunda parte. Revisar el resultado de `git diff --cached --stat` antes del commit.

Después, enviar a Tomás el RAR actualizado de `CorePulse-IA_Paquetes`. Ese archivo contiene la versión completa y una selección limpia de evidencia, sin temporales ni credenciales.

## 2 Tomás: revisión, pruebas y materiales finales

Usar su cuenta de GitHub. Debe tener permisos de colaborador en `maxicpa/CorePulse-IA` para poder hacer push. Si no los tiene, Maximiliano puede invitarlo desde Settings > Collaborators del repositorio.

Extraer el RAR en Descargas, de forma que exista `Downloads\CorePulse-IA`. En su equipo, clonar el repositorio a una carpeta nueva:

```powershell
$proyectos = Join-Path $env:USERPROFILE 'Documents\Proyectos'
New-Item -ItemType Directory -Path $proyectos -Force | Out-Null
$clon = Join-Path $proyectos 'CorePulse-IA-equipo'
git clone https://github.com/maxicpa/CorePulse-IA.git $clon
Set-Location -LiteralPath $clon
$paquete = Join-Path $env:USERPROFILE 'Downloads\CorePulse-IA'
```

Si `CorePulse-IA-equipo` ya existe como clon, entrar en ella y ejecutar `git pull --ff-only origin main` en lugar de volver a clonarla.

Copiar sólo el material pendiente del RAR al clon; la carpeta `.git` del clon se conserva:

```powershell
foreach ($carpeta in @('tests', 'docs', 'documentos', 'evidence')) {
    Copy-Item -LiteralPath (Join-Path $paquete $carpeta) -Destination . -Recurse -Force
}
foreach ($archivo in @('README.md', 'LEEME_PRIMERO_EP2.md', 'COMO_CORROBORAR_EP2.md', 'VERSION_EP2.txt')) {
    Copy-Item -LiteralPath (Join-Path $paquete $archivo) -Destination . -Force
}
```

Revisar memoria, pruebas, informe y sus reflexiones. Preparar el entorno y comprobar:

```powershell
python -m pip install -r requirements.txt
python tools\preparar_memoria_semantica.py
python -m pytest -q
python tools\corroborar_entrega_ep2.py
```

Se esperan 58 pruebas aprobadas y corroboración PASS. Groq no es necesario para estos comandos; la evidencia de las llamadas reales ya está guardada. La demo semántica puede repetirse con `python tools/demo_memoria_semantica_ep2.py`.

Revisar la identidad de Git antes de confirmar. Debe corresponder a Tomás y a su correo de GitHub:

```powershell
git config user.name
git config user.email
```

Luego publicar la segunda parte:

```powershell
git add -- tests docs documentos evidence README.md LEEME_PRIMERO_EP2.md COMO_CORROBORAR_EP2.md VERSION_EP2.txt
git diff --cached --stat
git commit -m "EP2: validar memoria semantica y completar documentacion y evidencias"
git push origin main
```

Los comandos confirman el material que revisa cada integrante. Si Tomás realiza ajustes adicionales, debe incluir los archivos correspondientes y volver a comprobarlos antes de publicar.

## 3 Comprobación de cierre

En GitHub, revisar que `main` tenga ambos commits, el README actualizado, `documentos/` con PDF y PPT y el workflow de Actions aprobado. El equipo entrega el informe y el mismo enlace del repositorio por AVA/correo. La presentación y las preguntas se preparan con el guion compartido.

No se han creado commits ni realizado publicaciones automáticamente desde la preparación local. Los pasos anteriores los ejecuta cada integrante.
