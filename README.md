# 🌐 Ray Tracer - Proyecto de Renderizado 3D

Este proyecto implementa un **Ray Tracer** en Python usando Pygame que renderiza esferas 3D con diferentes tipos de materiales y efectos visuales avanzados.

## 📋 Descripción

El programa genera una escena 3D con **6 esferas** que demuestran diferentes propiedades de materiales:
- **Esferas opacas** con iluminación difusa y especular
- **Esferas reflectivas** tipo metálico (oro y plata)
- **Esferas transparentes** con refracción (cristal y agua)

### 🎯 Características Principales

- **Ray Tracing completo** con reflexiones y refracciones
- **Environment Mapping** para fondos realistas (soporta HDR, JPG, PNG)
- **Iluminación Phong** con múltiples fuentes de luz
- **Detección de sombras** para mayor realismo
- **Materiales físicamente plausibles**
- **Exportación de imágenes** en formato BMP

## 🖥️ Requisitos del Sistema

- Python 3.7+
- Pygame 2.0+

```bash
pip install pygame
```

## 🚀 Cómo Ejecutar

1. **Clona o descarga** el repositorio
2. **Ejecuta el programa principal**:
   ```bash
   python main.py
   ```

## 🎮 Controles

| Tecla | Acción |
|-------|--------|
| `ESC` | Salir del programa |
| `ENTER` | Guardar imagen como 'spheres_scene.bmp' |
| `R` | Re-renderizar la escena |
| `ESPACIO` | Mostrar información de archivos en directorio |

## 🌅 Environment Maps

El programa busca automáticamente archivos de environment map en este orden:
1. `environment.hdr`
2. `skybox.hdr`
3. `hdri.hdr`
4. `environment.jpg`
5. `skybox.jpg`
6. `environment.png`
7. `skybox.png`

### Para agregar tu propio fondo:
1. Coloca tu archivo HDR o imagen en el directorio del proyecto
2. Nómbralo según la lista anterior
3. El programa lo cargará automáticamente

## 🎨 Estructura de la Escena

### Esferas Renderizadas:

| Tipo | Posición | Material | Propiedades |
|------|----------|----------|-------------|
| **Roja Opaca** | (-2, 1, -5) | Difuso | Sin reflexión ni transparencia |
| **Azul Opaca** | (2, 1, -5) | Difuso | Sin reflexión ni transparencia |
| **Dorada Reflectiva** | (-2, -1, -5) | Metálico | 80% reflexión |
| **Plateada Reflectiva** | (2, -1, -5) | Metálico | 90% reflexión |
| **Verde Transparente** | (-2, 0, -3) | Cristal | 80% transparencia, índice 1.5 |
| **Cyan Transparente** | (2, 0, -3) | Agua | 70% transparencia, índice 1.33 |

### Iluminación:
- **Luz principal**: Blanca cenital (0, 4, 0)
- **Luz azul fría**: Lateral izquierda (-4, 2, -2)
- **Luz cálida**: Posterior derecha (4, -2, -8)

## 📁 Estructura del Código

```
├── main.py              # Programa principal y bucle de eventos
├── gl.py                # Motor de Ray Tracing
│   ├── Material         # Clase para propiedades de materiales
│   ├── Sphere          # Geometría de esferas con intersección de rayos
│   ├── Light           # Fuentes de iluminación
│   ├── Environment Maps # Cargador de fondos HDR/imagen
│   └── Renderer        # Motor principal de renderizado
└── README.md           # Este archivo
```

## 🔧 Tecnologías Utilizadas

- **Python 3** - Lenguaje principal
- **Pygame** - Interfaz gráfica y manejo de eventos
- **Matemáticas 3D** - Álgebra vectorial para ray tracing
- **Algoritmos de renderizado**:
  - Ray-sphere intersection
  - Phong shading model
  - Reflexión y refracción
  - Shadow mapping

## 🎓 Conceptos Implementados

### Ray Tracing Fundamentals:
- **Lanzamiento de rayos** desde la cámara
- **Intersección geométrica** con primitivas 3D
- **Cálculo de normales** en superficies

### Iluminación Física:
- **Modelo de Phong** (ambiente + difusa + especular)
- **Reflexión especular** para metales
- **Refracción** según ley de Snell
- **Mapeo de entorno** para iluminación global

### Optimizaciones:
- **Early ray termination** para eficiencia
- **Shadow bias** para evitar auto-sombreado
- **Tone mapping** para imágenes HDR

## 📸 Resultado

El programa genera una imagen foto-realista que muestra:
- ✨ Reflexiones nítidas en esferas metálicas
- 🔍 Refracciones realistas en materiales transparentes
- 🌗 Sombras suaves proyectadas por objetos
- 🌅 Iluminación ambiental del environment map

## 🏗️ Extensiones Posibles

- **Más geometrías**: Planos, triángulos, modelos OBJ
- **Efectos avanzados**: Motion blur, depth of field
- **Aceleración**: Estructuras espaciales (BVH, Octree)
- **Materiales PBR**: Metallic/roughness workflow
- **Post-procesado**: Tone mapping, bloom, anti-aliasing

---