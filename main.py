import pygame
import os
from gl import *

width = 800
height = 600
pygame.init()
screen = pygame.display.set_mode((width, height), pygame.SCALED)
clock = pygame.time.Clock()
rend = Renderer(screen)

# Crear la escena con las 6 esferas
rend.create_sphere_scene()

# Configurar cámara
rend.set_camera((0, 0, 2))

# Intentar cargar environment maps en orden de preferencia
environment_files = [
    "environment.hdr",
    "skybox.hdr", 
    "hdri.hdr",
    "environment.jpg",
    "skybox.jpg",
    "environment.png",
    "skybox.png"
]

environment_loaded = False
for env_file in environment_files:
    if os.path.exists(env_file):
        print(f"Intentando cargar: {env_file}")
        if rend.load_environment_map(env_file):
            environment_loaded = True
            break

if not environment_loaded:
    print("No se encontró ningún environment map.")
    print("Archivos buscados:", environment_files)
    print("Renderizando con fondo por defecto.")
    print("\nPara usar un environment map:")
    print("1. Coloca tu archivo .hdr, .jpg o .png en este directorio")
    print("2. Nómbralo como uno de estos:", environment_files[:3])

print("\nRayTracer - Esferas con diferentes materiales")
print("Controles:")
print("- ESC: Salir")
print("- ENTER: Guardar imagen")
print("- R: Re-renderizar")
print("- ESPACIO: Información de archivos en directorio")

running = True
while running:
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                running = False
            elif e.key == pygame.K_RETURN:
                filename = "spheres_scene.bmp"
                rend.save_bmp(filename)
                print(f"Imagen guardada como {filename}")
            elif e.key == pygame.K_r:
                rend.raytracing_completed = False
                print("Re-renderizando...")
            elif e.key == pygame.K_SPACE:
                print("\n=== Archivos en directorio actual ===")
                files = os.listdir(".")
                image_files = [f for f in files if f.lower().endswith(('.hdr', '.jpg', '.jpeg', '.png', '.bmp'))]
                if image_files:
                    print("Archivos de imagen encontrados:")
                    for f in image_files:
                        size = os.path.getsize(f)
                        print(f"  - {f} ({size} bytes)")
                else:
                    print("No se encontraron archivos de imagen.")
                print("=======================================\n")

    rend.glClear()
    rend.glRender()

    env_status = "Con Environment Map" if rend.environment_map else "Sin Environment Map"
    pygame.display.set_caption(f"Esferas {env_status} | ESC: Salir | ENTER: Guardar | ESPACIO: Info")
    pygame.display.flip()
    clock.tick(60)

pygame.quit()