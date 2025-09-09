import pygame
import math
import struct
import os

RAYTRACER = 3 

# ============= CLASES PARA RAYTRACING =============

class Material:
    def __init__(self, diffuse=(1,1,1), specular=(1,1,1), ambient=(0.1,0.1,0.1), 
                 shininess=32, reflectivity=0.0, transparency=0.0, refractive_index=1.0):
        self.diffuse = diffuse     
        self.specular = specular    
        self.ambient = ambient      
        self.shininess = shininess  
        self.reflectivity = reflectivity  
        self.transparency = transparency
        self.refractive_index = refractive_index

class Sphere:
    def __init__(self, center, radius, material):
        self.center = center     
        self.radius = radius     
        self.material = material  
    
    def ray_intersect(self, ray_origin, ray_direction):
        # Vector del origen del rayo al centro de la esfera
        oc = [ray_origin[i] - self.center[i] for i in range(3)]
        
        # Coeficientes de la ecuación cuadrática
        a = sum(ray_direction[i] * ray_direction[i] for i in range(3))
        b = 2.0 * sum(oc[i] * ray_direction[i] for i in range(3))
        c = sum(oc[i] * oc[i] for i in range(3)) - self.radius * self.radius
        
        # Discriminante
        discriminant = b * b - 4 * a * c
        
        if discriminant < 0:
            return None  
        
        sqrt_discriminant = math.sqrt(discriminant)
        t1 = (-b - sqrt_discriminant) / (2 * a)
        t2 = (-b + sqrt_discriminant) / (2 * a)
        
        if t1 > 0.001:  
            return t1
        elif t2 > 0.001:
            return t2
        else:
            return None
    
    def get_normal(self, point):
        """Obtiene la normal en un punto de la superficie de la esfera"""
        normal = [(point[i] - self.center[i]) / self.radius for i in range(3)]
        return normal

class Light:
    def __init__(self, position, color=(1,1,1), intensity=1.0):
        self.position = position
        self.color = color
        self.intensity = intensity

class SimpleEnvironmentMap:
    """Environment map más simple que funciona con archivos de imagen comunes"""
    def __init__(self, filename):
        self.width = 0
        self.height = 0
        self.pixels = []
        self.load_image(filename)
    
    def load_image(self, filename):
        """Carga una imagen usando pygame (soporta JPG, PNG, etc.)"""
        try:
            # Intentar cargar como imagen normal primero
            surface = pygame.image.load(filename)
            self.width = surface.get_width()
            self.height = surface.get_height()
            
            print(f"Cargando imagen: {filename} ({self.width}x{self.height})")
            
            # Convertir a array de píxeles - CORREGIR ORIENTACIÓN
            self.pixels = []
            for y in range(self.height):
                row = []
                for x in range(self.width):
                    color = surface.get_at((x, y))
                    # Convertir a formato flotante [0-1]
                    rgb = (color.r / 255.0, color.g / 255.0, color.b / 255.0)
                    row.append(rgb)
                self.pixels.append(row)
            
            print(f"Environment map cargado exitosamente: {filename}")
            
        except Exception as e:
            print(f"Error cargando imagen {filename}: {e}")
            self.create_fallback_sky()
    
    def create_fallback_sky(self):
        """Crea un cielo de respaldo si no se puede cargar la imagen"""
        print("Creando environment map de respaldo...")
        self.width = 512
        self.height = 256
        self.pixels = []
        
        for y in range(self.height):
            row = []
            for x in range(self.width):
                # Crear un gradiente de cielo simple
                t = y / self.height  # 0 = arriba, 1 = abajo
                
                # Cielo azul que se desvanece hacia el horizonte
                if t < 0.5:  # Parte superior del cielo
                    # Azul oscuro arriba a azul claro
                    blue_factor = 1.0 - t * 0.5
                    color = (0.3 * blue_factor, 0.6 * blue_factor, 1.0 * blue_factor)
                else:  # Parte inferior hacia el horizonte
                    # Azul claro a blanco/amarillo
                    horizon_factor = (t - 0.5) * 2
                    color = (
                        0.5 + 0.5 * horizon_factor,
                        0.7 + 0.3 * horizon_factor,
                        0.9 + 0.1 * horizon_factor
                    )
                
                row.append(color)
            self.pixels.append(row)
    
    def sample(self, direction):
        """Muestrea el environment map usando la dirección del rayo - CORREGIDO"""
        if not self.pixels:
            return (0.5, 0.7, 1.0)  # Azul cielo por defecto
        
        # Convertir dirección 3D a coordenadas esféricas
        x, y, z = direction
        
        # Normalizar el vector
        length = math.sqrt(x*x + y*y + z*z)
        if length == 0:
            return (0.5, 0.7, 1.0)
        x, y, z = x/length, y/length, z/length
        
        # CORREGIR: Convertir a coordenadas UV para mapeo esférico
        # Mapeo equirectangular estándar
        u = 0.5 + math.atan2(z, x) / (2 * math.pi)
        
        # CORREGIR: Invertir V para que el cielo esté arriba
        # Original: v = 0.5 - math.asin(max(-1, min(1, y))) / math.pi
        v = 0.5 + math.asin(max(-1, min(1, y))) / math.pi
        
        # Asegurar que U y V estén en [0,1]
        u = u % 1.0
        v = max(0, min(1, v))
        
        # Convertir a coordenadas de pixel
        px = int(u * (self.width - 1))
        py = int(v * (self.height - 1))
        
        # Asegurar coordenadas válidas
        px = max(0, min(self.width - 1, px))
        py = max(0, min(self.height - 1, py))
        
        return self.pixels[py][px]

class HDREnvironmentMap:
    """Environment map para archivos HDR específicamente"""
    def __init__(self, filename):
        self.width = 0
        self.height = 0
        self.pixels = []
        self.load_hdr(filename)
    
    def load_hdr(self, filename):
        """Carga un archivo HDR en formato Radiance (.hdr)"""
        try:
            print(f"Intentando cargar HDR: {filename}")
            
            with open(filename, 'rb') as f:
                # Leer y verificar la cabecera
                line = f.readline()
                
                # Intentar decodificar como ASCII primero
                try:
                    header_line = line.decode('ascii').strip()
                except:
                    header_line = line.decode('utf-8', errors='ignore').strip()
                
                print(f"Primera línea del archivo: '{header_line}'")
                
                # Verificar si es un archivo HDR válido
                if not (header_line.startswith('#?RADIANCE') or 
                       header_line.startswith('#?RGBE') or
                       'RADIANCE' in header_line):
                    raise ValueError(f"No es un archivo HDR válido. Primera línea: {header_line}")
                
                # Leer líneas de cabecera
                resolution_found = False
                while True:
                    line = f.readline()
                    if not line:
                        break
                    
                    try:
                        line_str = line.decode('ascii').strip()
                    except:
                        line_str = line.decode('utf-8', errors='ignore').strip()
                    
                    print(f"Línea de cabecera: '{line_str}'")
                    
                    # Buscar línea de resolución
                    if line_str.startswith('-Y') and '+X' in line_str:
                        # Formato típico: -Y height +X width
                        parts = line_str.split()
                        try:
                            self.height = int(parts[1])
                            self.width = int(parts[3])
                            resolution_found = True
                            print(f"Resolución encontrada: {self.width}x{self.height}")
                            break
                        except (ValueError, IndexError):
                            continue
                    elif line_str.startswith('+X') and '-Y' in line_str:
                        # Formato alternativo: +X width -Y height
                        parts = line_str.split()
                        try:
                            self.width = int(parts[1])
                            self.height = int(parts[3])
                            resolution_found = True
                            print(f"Resolución encontrada: {self.width}x{self.height}")
                            break
                        except (ValueError, IndexError):
                            continue
                    elif line_str == '':
                        # Línea vacía, podría indicar fin de cabecera
                        continue
                
                if not resolution_found:
                    raise ValueError("No se pudo encontrar la resolución en el archivo HDR")
                
                if self.width <= 0 or self.height <= 0:
                    raise ValueError(f"Resolución inválida: {self.width}x{self.height}")
                
                # Leer datos de píxeles (versión simplificada)
                print("Leyendo datos de píxeles...")
                self.pixels = []
                
                for y in range(self.height):
                    scanline = []
                    for x in range(self.width):
                        # Leer 4 bytes (RGBE)
                        rgbe_data = f.read(4)
                        if len(rgbe_data) < 4:
                            # Si no hay suficientes datos, rellenar con color por defecto
                            scanline.append((0.5, 0.7, 1.0))
                        else:
                            rgb = self.rgbe_to_rgb(rgbe_data)
                            scanline.append(rgb)
                    
                    self.pixels.append(scanline)
                    
                    # Mostrar progreso cada 10%
                    if (y + 1) % max(1, self.height // 10) == 0:
                        progress = (y + 1) / self.height * 100
                        print(f"Progreso carga HDR: {progress:.1f}%")
                
                print(f"HDR cargado exitosamente: {filename} ({self.width}x{self.height})")
                
        except Exception as e:
            print(f"Error cargando HDR {filename}: {e}")
            print("Creando environment map de respaldo...")
            self.create_fallback_sky()
    
    def rgbe_to_rgb(self, rgbe):
        """Convierte formato RGBE a RGB flotante con tone mapping"""
        if len(rgbe) < 4:
            return (0.5, 0.7, 1.0)
        
        r, g, b, e = rgbe
        
        if e == 0:
            return (0, 0, 0)
        
        # Decodificar formato RGBE
        f = pow(2.0, e - 128 - 8)
        rgb = (r * f, g * f, b * f)
        
        # Aplicar tone mapping simple para evitar valores muy brillantes
        def tone_map(c):
            return c / (1.0 + c * 0.5)
        
        return (tone_map(rgb[0]), tone_map(rgb[1]), tone_map(rgb[2]))
    
    def create_fallback_sky(self):
        """Crea un cielo de respaldo"""
        self.width = 512
        self.height = 256
        self.pixels = []
        
        for y in range(self.height):
            row = []
            for x in range(self.width):
                t = y / self.height
                if t < 0.5:
                    blue_factor = 1.0 - t * 0.5
                    color = (0.2 * blue_factor, 0.5 * blue_factor, 0.9 * blue_factor)
                else:
                    horizon_factor = (t - 0.5) * 2
                    color = (
                        0.4 + 0.4 * horizon_factor,
                        0.6 + 0.3 * horizon_factor,
                        0.8 + 0.2 * horizon_factor
                    )
                row.append(color)
            self.pixels.append(row)
    
    def sample(self, direction):
        """Muestrea el environment map usando la dirección del rayo - CORREGIDO"""
        if not self.pixels:
            return (0.5, 0.7, 1.0)
        
        x, y, z = direction
        length = math.sqrt(x*x + y*y + z*z)
        if length == 0:
            return (0.5, 0.7, 1.0)
        x, y, z = x/length, y/length, z/length
        
        # CORREGIR: Mapeo equirectangular con orientación correcta
        u = 0.5 + math.atan2(z, x) / (2 * math.pi)
        
        # CORREGIR: Invertir V para orientación correcta
        v = 0.5 + math.asin(max(-1, min(1, y))) / math.pi
        
        u = u % 1.0
        v = max(0, min(1, v))
        
        px = int(u * (self.width - 1))
        py = int(v * (self.height - 1))
        
        px = max(0, min(self.width - 1, px))
        py = max(0, min(self.height - 1, py))
        
        return self.pixels[py][px]

# ============= RENDERER PRINCIPAL =============

class Renderer(object):
    def __init__(self, screen):
        self.screen = screen
        _, _, self.width, self.height = self.screen.get_rect()
        
        # Variables de raytracing
        self.spheres = []
        self.lights = []
        self.camera_pos = (0, 0, 0)
        self.background_color = (0.1, 0.1, 0.2)
        self.max_depth = 5
        self.environment_map = None
        
        # Control de renderizado
        self.raytracing_completed = False
        
        # Configuración de cámara
        self.fov_deg = 60
        
        # Inicializar colores y limpiar
        self.glClearColor(0.0, 0.0, 0.0)
        self.glClear()

    # ============= FUNCIONES BÁSICAS =============
    
    def normalize_vec3(self, v):
        l = math.sqrt(v[0]*v[0] + v[1]*v[1] + v[2]*v[2])
        if l == 0:
            return [0,0,0]
        return [v[0]/l, v[1]/l, v[2]/l]

    def dot_product(self, a, b):
        return sum(a[i] * b[i] for i in range(3))
    
    def vector_subtract(self, a, b):
        return [a[i] - b[i] for i in range(3)]
    
    def vector_add(self, a, b):
        return [a[i] + b[i] for i in range(3)]
    
    def vector_scale(self, vector, scalar):
        return [vector[i] * scalar for i in range(3)]
    
    def reflect(self, incident, normal):
        dot = self.dot_product(incident, normal)
        return self.vector_subtract(incident, self.vector_scale(normal, 2 * dot))
    
    def refract(self, incident, normal, eta):
        dot_ni = self.dot_product(incident, normal)
        k = 1.0 - eta * eta * (1.0 - dot_ni * dot_ni)
        
        if k < 0.0:
            return None
        
        sqrt_k = math.sqrt(k)
        refracted = self.vector_subtract(
            self.vector_scale(incident, eta),
            self.vector_scale(normal, eta * dot_ni + sqrt_k)
        )
        return refracted

    # ============= FUNCIONES GL =============
    
    def glClearColor(self, r, g, b):
        self.clearColor = [max(0,min(1,r)), max(0,min(1,g)), max(0,min(1,b))]

    def glClear(self):
        if not self.raytracing_completed:
            c = [int(i*255) for i in self.clearColor]
            self.screen.fill(c)
            self.frameBuffer = [[self.clearColor for _ in range(self.height)] for _ in range(self.width)]
            self.raytracing_completed = False

    def glPoint(self, x, y, color):
        x = int(round(x))
        y = int(round(y))
        if 0 <= x < self.width and 0 <= y < self.height:
            col = [int(max(0,min(1,c))*255) for c in color]
            self.screen.set_at((x, self.height - 1 - y), col)
            self.frameBuffer[x][y] = [c/255 for c in col]

    # ============= FUNCIONES DE RAYTRACING =============
    
    def add_sphere(self, sphere):
        self.spheres.append(sphere)
    
    def add_light(self, light):
        self.lights.append(light)
    
    def set_camera(self, position):
        self.camera_pos = position
        self.raytracing_completed = False
    
    def load_environment_map(self, filename):
        """Carga un environment map (HDR o imagen normal)"""
        if not os.path.exists(filename):
            print(f"Archivo no encontrado: {filename}")
            return False
        
        try:
            file_ext = os.path.splitext(filename)[1].lower()
            
            if file_ext == '.hdr':
                print("Detectado archivo HDR, usando cargador HDR...")
                self.environment_map = HDREnvironmentMap(filename)
            else:
                print(f"Detectado archivo {file_ext}, usando cargador de imagen simple...")
                self.environment_map = SimpleEnvironmentMap(filename)
            
            self.raytracing_completed = False
            return True
            
        except Exception as e:
            print(f"Error general cargando environment map: {e}")
            return False
    
    def ray_intersect_scene(self, ray_origin, ray_direction):
        closest_t = float('inf')
        closest_sphere = None
        
        for sphere in self.spheres:
            t = sphere.ray_intersect(ray_origin, ray_direction)
            if t is not None and t < closest_t:
                closest_t = t
                closest_sphere = sphere
        
        if closest_sphere is None:
            return None, None
        
        return closest_t, closest_sphere
    
    def is_in_shadow(self, point, light_pos):
        light_dir = self.normalize_vec3(self.vector_subtract(light_pos, point))
        shadow_ray_origin = self.vector_add(point, self.vector_scale(light_dir, 0.001))
        
        t, _ = self.ray_intersect_scene(shadow_ray_origin, light_dir)
        
        if t is not None:
            light_distance = math.sqrt(sum((light_pos[i] - point[i])**2 for i in range(3)))
            return t < light_distance
        
        return False
    
    def phong_shading(self, point, normal, view_dir, material):
        color = [0, 0, 0]
        
        # Iluminación ambiente mejorada con environment map
        if self.environment_map:
            env_color = self.environment_map.sample(normal)
            ambient = [material.ambient[i] * env_color[i] * 0.4 for i in range(3)]
        else:
            ambient = [material.ambient[i] * 0.3 for i in range(3)]
        color = self.vector_add(color, ambient)
        
        for light in self.lights:
            if self.is_in_shadow(point, light.position):
                continue
            
            light_dir = self.normalize_vec3(self.vector_subtract(light.position, point))
            
            # Difusa
            n_dot_l = max(0, self.dot_product(normal, light_dir))
            diffuse = [
                material.diffuse[i] * light.color[i] * light.intensity * n_dot_l
                for i in range(3)
            ]
            color = self.vector_add(color, diffuse)
            
            # Especular
            if n_dot_l > 0:
                reflect_dir = self.reflect(self.vector_scale(light_dir, -1), normal)
                r_dot_v = max(0, self.dot_product(reflect_dir, view_dir))
                specular_intensity = pow(r_dot_v, material.shininess)
                specular = [
                    material.specular[i] * light.color[i] * light.intensity * specular_intensity
                    for i in range(3)
                ]
                color = self.vector_add(color, specular)
        
        return [min(1, max(0, c)) for c in color]
    
    def trace_ray(self, ray_origin, ray_direction, depth=0):
        if depth >= self.max_depth:
            if self.environment_map:
                return self.environment_map.sample(ray_direction)
            return self.background_color
        
        t, sphere = self.ray_intersect_scene(ray_origin, ray_direction)
        
        if sphere is None:
            if self.environment_map:
                return self.environment_map.sample(ray_direction)
            return self.background_color
        
        hit_point = [ray_origin[i] + t * ray_direction[i] for i in range(3)]
        normal = sphere.get_normal(hit_point)
        view_dir = self.normalize_vec3(self.vector_subtract(ray_origin, hit_point))
        
        color = self.phong_shading(hit_point, normal, view_dir, sphere.material)
        
        # Reflexión
        reflection_color = [0, 0, 0]
        if sphere.material.reflectivity > 0:
            reflect_dir = self.reflect(ray_direction, normal)
            reflect_origin = self.vector_add(hit_point, self.vector_scale(normal, 0.001))
            reflection_color = self.trace_ray(reflect_origin, reflect_dir, depth + 1)
        
        # Refracción
        refraction_color = [0, 0, 0]
        if sphere.material.transparency > 0:
            entering = self.dot_product(ray_direction, normal) < 0
            eta = 1.0 / sphere.material.refractive_index if entering else sphere.material.refractive_index
            surface_normal = normal if entering else self.vector_scale(normal, -1)
            
            refract_dir = self.refract(ray_direction, surface_normal, eta)
            if refract_dir:
                refract_origin = self.vector_subtract(hit_point, self.vector_scale(surface_normal, 0.001))
                refraction_color = self.trace_ray(refract_origin, refract_dir, depth + 1)
        
        # Combinar colores
        final_color = [0, 0, 0]
        for i in range(3):
            final_color[i] = (
                color[i] * (1 - sphere.material.reflectivity - sphere.material.transparency) +
                reflection_color[i] * sphere.material.reflectivity +
                refraction_color[i] * sphere.material.transparency
            )
        
        return final_color
    
    def render_raytracing(self):
        if self.raytracing_completed:
            return
        
        print("Renderizando raytracing...")
        
        fov = self.fov_deg
        aspect_ratio = self.width / self.height
        scale = math.tan(math.radians(fov * 0.5))
        
        for y in range(self.height):
            if y % 50 == 0:
                print(f"Progreso renderizado: {y}/{self.height} líneas ({y/self.height*100:.1f}%)")
            for x in range(self.width):
                px = (2 * (x + 0.5) / self.width - 1) * aspect_ratio * scale
                py = (1 - 2 * (y + 0.5) / self.height) * scale
                
                ray_direction = self.normalize_vec3([px, py, -1])
                color = self.trace_ray(self.camera_pos, ray_direction)
                self.glPoint(x, y, color)
        
        self.raytracing_completed = True
        print("¡Raytracing completado!")

    def glRender(self):
        self.render_raytracing()

    def create_sphere_scene(self):
        # Limpiar escena
        self.spheres = []
        self.lights = []
        
        # ============= ESFERAS OPACAS =============
        opaque_red = Material(
            diffuse=(0.8, 0.2, 0.2),
            specular=(0.9, 0.9, 0.9),
            ambient=(0.08, 0.02, 0.02),
            shininess=64,
            reflectivity=0.0,
            transparency=0.0
        )
        self.add_sphere(Sphere((-2, 1, -5), 0.8, opaque_red))
        
        opaque_blue = Material(
            diffuse=(0.2, 0.2, 0.8),
            specular=(0.9, 0.9, 0.9),
            ambient=(0.02, 0.02, 0.08),
            shininess=32,
            reflectivity=0.0,
            transparency=0.0
        )
        self.add_sphere(Sphere((2, 1, -5), 0.8, opaque_blue))
        
        # ============= ESFERAS REFLECTIVAS =============
        reflective_gold = Material(
            diffuse=(0.7, 0.5, 0.1),
            specular=(1.0, 1.0, 1.0),
            ambient=(0.07, 0.05, 0.01),
            shininess=128,
            reflectivity=0.8,
            transparency=0.0
        )
        self.add_sphere(Sphere((-2, -1, -5), 0.8, reflective_gold))
        
        reflective_silver = Material(
            diffuse=(0.6, 0.6, 0.6),
            specular=(1.0, 1.0, 1.0),
            ambient=(0.06, 0.06, 0.06),
            shininess=256,
            reflectivity=0.9,
            transparency=0.0
        )
        self.add_sphere(Sphere((2, -1, -5), 0.8, reflective_silver))
        
        # ============= ESFERAS TRANSPARENTES =============
        transparent_green = Material(
            diffuse=(0.1, 0.8, 0.1),
            specular=(1.0, 1.0, 1.0),
            ambient=(0.01, 0.08, 0.01),
            shininess=128,
            reflectivity=0.1,
            transparency=0.8,
            refractive_index=1.5
        )
        self.add_sphere(Sphere((-2, 0, -3), 0.6, transparent_green))
        
        transparent_cyan = Material(
            diffuse=(0.1, 0.6, 0.8),
            specular=(1.0, 1.0, 1.0),
            ambient=(0.01, 0.06, 0.08),
            shininess=64,
            reflectivity=0.2,
            transparency=0.7,
            refractive_index=1.33
        )
        self.add_sphere(Sphere((2, 0, -3), 0.6, transparent_cyan))
        
        # ============= ILUMINACIÓN =============
        self.add_light(Light((0, 4, 0), (1, 1, 1), 1.5))
        self.add_light(Light((-4, 2, -2), (0.8, 0.8, 1.0), 0.8))
        self.add_light(Light((4, -2, -8), (1.0, 0.8, 0.6), 0.6))
        
        print("Escena de esferas creada:")
        print("- 2 esferas opacas (roja y azul)")
        print("- 2 esferas reflectivas (dorada y plateada)")
        print("- 2 esferas transparentes (verde cristal y azul agua)")
    
    def save_bmp(self, filename):
        file_size = 54 + 3*self.width*self.height
        header = bytearray(54)
        header[0:2] = b'BM'
        header[2:6] = file_size.to_bytes(4,'little')
        header[10:14] = (54).to_bytes(4,'little')
        header[14:18] = (40).to_bytes(4,'little')
        header[18:22] = self.width.to_bytes(4,'little')
        header[22:26] = self.height.to_bytes(4,'little')
        header[26:28] = (1).to_bytes(2,'little')
        header[28:30] = (24).to_bytes(2,'little')

        pixel_data = bytearray()
        for y in range(self.height):
            for x in range(self.width):
                c = self.frameBuffer[x][y]
                b = int(c[2]*255); g = int(c[1]*255); r = int(c[0]*255)
                pixel_data.extend([b,g,r])
            pad = (4 - (self.width*3)%4)%4
            pixel_data.extend([0]*pad)

        with open(filename,'wb') as f:
            f.write(header)
            f.write(pixel_data)
        print(f"Archivo BMP guardado: {filename}")