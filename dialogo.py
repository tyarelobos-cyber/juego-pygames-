# pokemon_game_corregido.py
import pygame
import sys
import os
import random

# -------------------------
# 1. CONFIGURACIÓN Y CONSTANTES
# -------------------------
ANCHO = 800
ALTO = 600

NEGRO = (0, 0, 0)
BLANCO = (255, 255, 255)
GRIS_GBA = (220, 220, 220)
GRIS_FONDO = (150, 150, 150)
ROJO = (255, 0, 0)
VERDE_MAPA = (100, 150, 100)
VERDE_HIERBA = (80, 120, 80)
AMARILLO_PAR = (255, 255, 0)
NARANJA_QUEMADO = (255, 140, 0)
AZUL_DORMIDO = (0, 100, 200)

# Estados
ESTADO_ELEGIR_INICIAL = 10
ESTADO_MAPA = 0
ESTADO_BATALLA = 1
ESTADO_LUCHAR = 2
ESTADO_PELEA = 3
ESTADO_KO = 4
ESTADO_ATAQUE_ANIMACION = 5
ESTADO_DAÑO_ANIMACION = 6
ESTADO_MENU_CAMBIO = 7
ESTADO_RETIRADA = 8
ESTADO_ENTRADA = 9

# Variables de control (valores por defecto)
estado_actual = ESTADO_ELEGIR_INICIAL
indice_seleccion_inicial = 0
indice_seleccion = 0
indice_seleccion_ataque = 0
indice_seleccion_cambio = 0

atacante_animacion = None
defensor_animacion = None
frames_animacion = 0
MAX_FRAMES_ATAQUE = 10
temblor_frames = 0

hp_inicial = 0
hp_final = 0
frames_reduccion = 0
MAX_FRAMES_REDUCCION = 15

frames_animacion_cambio = 0
MAX_FRAMES_CAMBIO = 20
pokemon_entrante = None

CONTEO_MENSAJE_AUTO = 60
opciones_menu_batalla = ["LUCHAR", "POKÉMON", "MOCHILA", "HUIR"]
opciones_menu_cambio = []
opciones_iniciales = []

movimiento_jugador = None
mensaje_batalla = ""
sub_estado_pelea = 0
contador_espera_mensaje = 0

# Tipos
TIPO_NORMAL = "Normal"
TIPO_FUEGO = "Fuego"
TIPO_AGUA = "Agua"
TIPO_PLANTA = "Planta"
TIPO_ELECTRICO = "Eléctrico"

TABLA_TIPOS = {
    TIPO_NORMAL: {TIPO_NORMAL: 1.0, TIPO_FUEGO: 1.0, TIPO_AGUA: 1.0, TIPO_PLANTA: 1.0, TIPO_ELECTRICO: 1.0},
    TIPO_FUEGO: {TIPO_NORMAL: 1.0, TIPO_FUEGO: 0.5, TIPO_AGUA: 0.5, TIPO_PLANTA: 2.0, TIPO_ELECTRICO: 1.0},
    TIPO_AGUA: {TIPO_NORMAL: 1.0, TIPO_FUEGO: 2.0, TIPO_AGUA: 0.5, TIPO_PLANTA: 0.5, TIPO_ELECTRICO: 1.0},
    TIPO_PLANTA: {TIPO_NORMAL: 1.0, TIPO_FUEGO: 0.5, TIPO_AGUA: 2.0, TIPO_PLANTA: 0.5, TIPO_ELECTRICO: 0.5},
    TIPO_ELECTRICO: {TIPO_NORMAL: 1.0, TIPO_FUEGO: 1.0, TIPO_AGUA: 2.0, TIPO_PLANTA: 0.5, TIPO_ELECTRICO: 0.5},
}

# -------------------------
# 2. UTILIDADES: CARGA Y TEXTO
# -------------------------
def cargar_imagen(nombre_archivo, escala=1.0):
    """
    Intenta cargar desde la carpeta del script o 'recursos'.
    Si falla, devuelve una superficie de marcador visible.
    """
    directorio_base = sys.path[0]
    posibles_rutas = [
        os.path.join(directorio_base, nombre_archivo),
        os.path.join(directorio_base, "recursos", nombre_archivo)
    ]
    for ruta in posibles_rutas:
        if os.path.exists(ruta):
            try:
                imagen = pygame.image.load(ruta).convert_alpha()
                if escala != 1.0:
                    nuevo_ancho = int(imagen.get_width() * escala)
                    nuevo_alto = int(imagen.get_height() * escala)
                    if nuevo_ancho > 0 and nuevo_alto > 0:
                        imagen = pygame.transform.scale(imagen, (nuevo_ancho, nuevo_alto))
                return imagen
            except Exception:
                # Si pygame falla en cargar (formato raro), pasar al marcador
                pass

    print(f"ADVERTENCIA: No se pudo cargar la imagen: {nombre_archivo}")
    # Marcador claro y visible
    marcador = pygame.Surface((80, 80), pygame.SRCALPHA)
    marcador.fill((120, 0, 0))
    return marcador


def dibujar_texto(superficie, texto, color, x, y, fuente=None):
    """
    Dibuja texto simple y soporta partes entre ** para negrita.
    Usa FUENTE_JUEGO como predeterminada.
    """
    global FUENTE_JUEGO, TAMAÑO_FUENTE
    if fuente is None:
        fuente = FUENTE_JUEGO

    # Dividir por ** para negrita
    partes = texto.split('**')
    x_offset = 0
    for i, parte in enumerate(partes):
        if parte == "":
            continue
        if i % 2 == 1:
            # parte entre ** -> negrita (usamos SysFont bold para garantizar)
            fuente_bold = pygame.font.SysFont(None, TAMAÑO_FUENTE, bold=True)
            render = fuente_bold.render(parte, True, color)
        else:
            render = fuente.render(parte, True, color)

        # Sombra ligera para legibilidad
        superficie.blit(fuente.render(parte, True, NEGRO), (x + x_offset + 1, y + 1))
        superficie.blit(render, (x + x_offset, y))
        x_offset += render.get_width()


# -------------------------
# 3. CLASES
# -------------------------
class Jugador(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        # Sprite sencillo por defecto (si falta imagen)
        self.image = cargar_imagen("entrenador.png", escala=0.5)
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y
        self.velocidad = 5
        # Posición original usada en batallas/animaciones
        self.pos_original = (self.rect.x, self.rect.y)

    def update(self, teclas_pulsadas, zonas_colision, zonas_hierba):
        dx, dy = 0, 0
        if teclas_pulsadas[pygame.K_LEFT] or teclas_pulsadas[pygame.K_a]: dx = -self.velocidad
        if teclas_pulsadas[pygame.K_RIGHT] or teclas_pulsadas[pygame.K_d]: dx = self.velocidad
        if teclas_pulsadas[pygame.K_UP] or teclas_pulsadas[pygame.K_w]: dy = -self.velocidad
        if teclas_pulsadas[pygame.K_DOWN] or teclas_pulsadas[pygame.K_s]: dy = self.velocidad

        nueva_rect = self.rect.move(dx, dy)
        colision = False
        if nueva_rect.left < 0 or nueva_rect.right > ANCHO or nueva_rect.top < 0 or nueva_rect.bottom > ALTO:
            colision = True

        if not colision:
            for zona in zonas_colision:
                if nueva_rect.colliderect(zona):
                    colision = True
                    break

        if not colision:
            self.rect = nueva_rect
            # Actualizamos pos_original en caso de usar en batalla
            self.pos_original = (self.rect.x, self.rect.y)
            # Si camina en hierba, posibilidad de batalla
            if (dx != 0 or dy != 0) and self.esta_en_hierba(zonas_hierba):
                if random.random() < 0.01:
                    return True  # iniciar batalla
        return False

    def esta_en_hierba(self, zonas_hierba):
        punto_colision = pygame.Rect(self.rect.centerx - 5, self.rect.bottom - 10, 10, 5)
        for zona in zonas_hierba:
            if punto_colision.colliderect(zona):
                return True
        return False


class Movimiento:
    def __init__(self, nombre, tipo, poder, precision, efecto_estado=None, prob_estado=0):
        self.nombre = nombre
        self.tipo = tipo
        self.poder = poder
        self.precision = precision
        self.efecto_estado = efecto_estado
        self.prob_estado = prob_estado


class Pokemon:
    def __init__(self, nombre, imagen_nombre, movimientos, tipo, escala_imagen=1.0, nivel=5):
        self.nombre = nombre
        self.imagen_nombre = imagen_nombre
        self.nivel = nivel
        self.image = cargar_imagen(imagen_nombre, escala_imagen)
        self.rect = self.image.get_rect()
        self.movimientos = movimientos
        self.tipo = tipo

        base_hp = 20; base_atk = 5; base_def = 5; base_spd = 5
        self.max_hp = base_hp + (nivel * 5)
        self.current_hp = self.max_hp
        self.current_hp_animado = self.max_hp
        self.attack = base_atk + (nivel * 2)
        self.defense = base_def + (nivel * 2)
        self.speed = base_spd + (nivel * 1)

        self.estado = None
        self.turnos_estado = 0
        self.exp = 0
        self.exp_base = 60
        self.exp_siguiente_nivel = self.calcular_exp_requerida(nivel + 1)

        # posiciones para animaciones en batalla (se calculan con ajustar_posicion_jugador)
        self.pos_original = (0, 0)
        self.pos_entrada = (0, 0)

    def aplicar_estado(self, estado_a_aplicar):
        if self.estado is None:
            if estado_a_aplicar == 'Quemado' and self.tipo == TIPO_FUEGO:
                return False
            self.estado = estado_a_aplicar
            if estado_a_aplicar == 'Dormido':
                self.turnos_estado = random.randint(2, 4)
            return True
        return False

    def puede_actuar(self):
        if self.estado == 'Dormido':
            self.turnos_estado -= 1
            if self.turnos_estado <= 0:
                self.estado = None
                self.turnos_estado = 0
                return True, f"¡**{self.nombre}** se despertó!"
            else:
                return False, f"¡**{self.nombre}** está dormido!"
        if self.estado == 'Paralizado':
            if random.random() < 0.25:
                return False, f"¡**{self.nombre}** está paralizado y no puede moverse!"
        return True, ""

    def recibir_dano(self, dano):
        self.current_hp -= dano
        if self.current_hp < 0: self.current_hp = 0
        return self.current_hp == 0

    def curar_hp(self, cantidad):
        self.current_hp += cantidad
        if self.current_hp > self.max_hp: self.current_hp = self.max_hp
        self.current_hp_animado = self.current_hp

    def calcular_exp_requerida(self, nivel):
        return 4 * (nivel ** 3) // 5

    def ganar_exp(self, exp_ganada):
        subio_nivel = False
        self.exp += exp_ganada
        while self.exp >= self.exp_siguiente_nivel:
            self.nivel += 1
            self.exp -= self.exp_siguiente_nivel
            self.exp_siguiente_nivel = self.calcular_exp_requerida(self.nivel + 1)
            self.mejorar_stats()
            subio_nivel = True
        return subio_nivel

    def mejorar_stats(self):
        self.max_hp += 5
        self.attack += 2
        self.defense += 2
        self.speed += 1
        self.current_hp = self.max_hp
        self.current_hp_animado = self.max_hp

    def ajustar_posicion_jugador(self):
        self.image = cargar_imagen(self.imagen_nombre, escala=0.3)
        self.rect = self.image.get_rect()
        self.rect.x = ANCHO // 12
        self.rect.y = ALTO - self.rect.height - 180
        self.pos_original = (self.rect.x, self.rect.y)
        self.pos_entrada = (self.rect.x, ALTO + self.rect.height)


class Equipo:
    def __init__(self, lista_pokemon):
        self.equipo = lista_pokemon
        self.activo = lista_pokemon[0] if lista_pokemon else None
        if self.activo:
            self.activo.ajustar_posicion_jugador()

    def preparar_cambio(self, nuevo_pokemon_index):
        nuevo_pokemon = self.equipo[nuevo_pokemon_index]
        if nuevo_pokemon.current_hp <= 0:
            return None, False, f"**{nuevo_pokemon.nombre}** está debilitado y no puede luchar."
        if nuevo_pokemon == self.activo:
            return None, False, f"**{nuevo_pokemon.nombre}** ya está luchando."
        return nuevo_pokemon, True, f"¡Vuelve, **{self.activo.nombre}**!"

    def realizar_cambio(self, nuevo_pokemon):
        self.activo = nuevo_pokemon
        self.activo.ajustar_posicion_jugador()
        return f"¡Adelante, **{self.activo.nombre}**!"

class PokemonSalvaje(Pokemon):
    def __init__(self, *args, **kwargs):
        kwargs['escala_imagen'] = 0.6
        super().__init__(*args, **kwargs)
        self.rect = self.image.get_rect()
        self.rect.x = ANCHO - self.rect.width - 50
        self.rect.y = ALTO // 4 - self.rect.height // 2 - 20
        self.pos_original = (self.rect.x, self.rect.y)


# -------------------------
# 4. INICIALIZACIÓN PYGAME, FUENTES, RECURSOS
# -------------------------
pygame.init()
try:
    pygame.mixer.init()
except Exception:
    # Si el sistema no tiene audio o falla, seguimos sin sonido
    pass

TAMAÑO_FUENTE = 24
RUTA_FUENTE_NORMAL = os.path.join(sys.path[0], 'pokemon_font.ttf')
RUTA_FUENTE_RECURSOS = os.path.join(sys.path[0], 'recursos', 'pokemon_font.ttf')
try:
    if os.path.exists(RUTA_FUENTE_NORMAL):
        FUENTE_JUEGO = pygame.font.Font(RUTA_FUENTE_NORMAL, TAMAÑO_FUENTE)
    elif os.path.exists(RUTA_FUENTE_RECURSOS):
        FUENTE_JUEGO = pygame.font.Font(RUTA_FUENTE_RECURSOS, TAMAÑO_FUENTE)
    else:
        FUENTE_JUEGO = pygame.font.Font(None, TAMAÑO_FUENTE)
except Exception:
    FUENTE_JUEGO = pygame.font.Font(None, TAMAÑO_FUENTE)

VENTANA = pygame.display.set_mode((ANCHO, ALTO))
pygame.display.set_caption("Pokémon Pygame (Elección Inicial y Batallas)")
RELOJ = pygame.time.Clock()

# Rutas de audio (opcional)
RUTA_MUSICA_BATALLA = os.path.join(sys.path[0], 'battle_theme.mp3')
RUTA_SONIDO_KO = os.path.join(sys.path[0], 'ko_sound.wav')

def reproducir_musica_batalla():
    try:
        if os.path.exists(RUTA_MUSICA_BATALLA):
            pygame.mixer.music.load(RUTA_MUSICA_BATALLA)
            pygame.mixer.music.play(-1)
    except Exception:
        pass

def detener_musica():
    try:
        pygame.mixer.music.stop()
    except Exception:
        pass

def reproducir_sonido_ko():
    try:
        if os.path.exists(RUTA_SONIDO_KO):
            s = pygame.mixer.Sound(RUTA_SONIDO_KO)
            s.play()
    except Exception:
        pass

# -------------------------
# 5. MOVIMIENTOS Y POKEMON DISPONIBLES
# -------------------------
placaje = Movimiento("Placaje", TIPO_NORMAL, 40, 1.0)
ascuas = Movimiento("Ascuas", TIPO_FUEGO, 40, 1.0, efecto_estado='Quemado', prob_estado=0.1)
chorro_agua = Movimiento("Chorro Agua", TIPO_AGUA, 50, 1.0)
hoja_afeitada = Movimiento("Hoja Afeitada", TIPO_PLANTA, 55, 1.0)
impactrueno = Movimiento("Impactrueno", TIPO_ELECTRICO, 40, 1.0)
latigo = Movimiento("LATIGO", TIPO_NORMAL, 0, 1.0, efecto_estado='Paralizado', prob_estado=0.3)
hipnosis = Movimiento("Hipnosis", TIPO_NORMAL, 0, 0.6, efecto_estado='Dormido', prob_estado=1.0)

POKEMON_DISPONIBLES = {
    "Pikachu": {"img": "pikachu.png", "tipo": TIPO_ELECTRICO, "movs": [placaje, impactrueno, latigo]},
    "Bulbasaur": {"img": "bulbasaur.png", "tipo": TIPO_PLANTA, "movs": [placaje, hoja_afeitada, hipnosis]},
    "Charmander": {"img": "charmander.png", "tipo": TIPO_FUEGO, "movs": [placaje, ascuas]},
    "Squirtle": {"img": "squirtle.png", "tipo": TIPO_AGUA, "movs": [placaje, chorro_agua]},
}

# INICIALES: creamos instancias (se pueden reemplazar por rutas reales)
INICIALES = [
    Pokemon("Bulbasaur", "bulbasaur.png", [placaje, hoja_afeitada], TIPO_PLANTA, escala_imagen=0.3, nivel=5),
    Pokemon("Charmander", "charmander.png", [placaje, ascuas], TIPO_FUEGO, escala_imagen=0.3, nivel=5),
    Pokemon("Squirtle", "squirtle.png", [placaje, chorro_agua], TIPO_AGUA, escala_imagen=0.3, nivel=5),
]
opciones_iniciales = [p.nombre for p in INICIALES]

def generar_pokemon_salvaje(nivel_base=8, rango_nivel=3):
    nombre_elegido = random.choice(list(POKEMON_DISPONIBLES.keys()))
    datos = POKEMON_DISPONIBLES[nombre_elegido]
    nivel_salvaje = random.randint(nivel_base, nivel_base + rango_nivel)
    pokemon = PokemonSalvaje(
        nombre=nombre_elegido,
        imagen_nombre=datos["img"],
        movimientos=datos["movs"],
        tipo=datos["tipo"],
        nivel=nivel_salvaje
    )
    return pokemon

# -------------------------
# 6. INICIALIZACIÓN VARIABLES GLOBALES Y ZONAS
# -------------------------
pokemon_salvaje = None
equipo_jugador = Equipo([])

entrenador = Jugador(400, 300)
grupo_sprites = pygame.sprite.Group()
grupo_sprites.add(entrenador)  # <-- ASEGURAMOS que el entrenador esté en el grupo

zonas_colision = [
    pygame.Rect(200, 200, 150, 150)
]
zonas_hierba = [
    pygame.Rect(50, 400, 300, 100),
    pygame.Rect(500, 100, 200, 150)
]

# Carga de imágenes globales (segura)
FONDO_BATALLA = cargar_imagen("fondo_batalla.png", escala=1.0)
# Ajustar a tamaño de ventana (si la imagen es marcador este escalado no falla)
try:
    FONDO_BATALLA = pygame.transform.scale(FONDO_BATALLA, (ANCHO, ALTO))
except Exception:
    pass

FONDO_INICIAL_IMG = cargar_imagen("fondo_inicial.png", escala=0.5)

# -------------------------
# 7. FUNCIONES DE COMBATE AUX (cálculo de daño)
# -------------------------
def calcular_dano(atacante, defensor, movimiento):
    mensaje_estado = ""
    # Estados y efectos no con daño
    if movimiento.poder == 0 or (movimiento.efecto_estado and random.random() < movimiento.prob_estado):
        if movimiento.efecto_estado and random.random() < movimiento.prob_estado:
            if defensor.estado not in ['Dormido']:
                if defensor.aplicar_estado(movimiento.efecto_estado):
                    mensaje_estado = f"¡**{defensor.nombre}** fue **{movimiento.efecto_estado}**!"
        if movimiento.poder == 0:
            return 0, "", mensaje_estado

    modificador_ataque_estado = 1.0
    if atacante.estado == 'Quemado' and movimiento.poder > 0:
        modificador_ataque_estado = 0.5

    stab = 1.0
    if movimiento.tipo == atacante.tipo:
        stab = 1.5

    efectividad = TABLA_TIPOS.get(defensor.tipo, {}).get(movimiento.tipo, 1.0)

    critico = 1.0
    if random.random() < 0.1:
        critico = 1.5

    dano_base = (atacante.nivel * movimiento.poder * modificador_ataque_estado) / max(1, defensor.defense)
    multiplicador_general = 0.5

    dano_final = int(dano_base * multiplicador_general * critico * stab * efectividad) + 1

    mensaje_efectividad = ""
    if efectividad == 2.0:
        mensaje_efectividad = "¡Es **súper efectivo**!"
    elif efectividad == 0.5:
        mensaje_efectividad = "No es muy efectivo..."
    elif efectividad == 0.0:
        mensaje_efectividad = "No tiene efecto."

    return dano_final, mensaje_efectividad, mensaje_estado

# -------------------------
# 8. BUCLE PRINCIPAL / JUGAR
# -------------------------
def jugar():
    global estado_actual, pokemon_salvaje
    global atacante_animacion, defensor_animacion, frames_animacion, temblor_frames
    global hp_inicial, hp_final, frames_reduccion, frames_animacion_cambio
    global pokemon_entrante, indice_seleccion, indice_seleccion_ataque
    global indice_seleccion_cambio, indice_seleccion_inicial, movimiento_jugador, mensaje_batalla
    global sub_estado_pelea, contador_espera_mensaje, equipo_jugador

    jugando = True
    # Asegurar índices iniciales
    indice_seleccion_inicial_local = 0

    while jugando:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                jugando = False

            if evento.type == pygame.KEYDOWN:
                # ---- ELECCIÓN INICIAL ----
                if estado_actual == ESTADO_ELEGIR_INICIAL:
                    num_iniciales = len(INICIALES)
                    if evento.key == pygame.K_LEFT or evento.key == pygame.K_a:
                        if indice_seleccion_inicial > 0:
                            indice_seleccion_inicial_local = indice_seleccion_inicial_local - 1
                            # sincronizar global
                            globals()['indice_seleccion_inicial'] = max(0, indice_seleccion_inicial_local)
                    elif evento.key == pygame.K_RIGHT or evento.key == pygame.K_d:
                        if indice_seleccion_inicial_local < num_iniciales - 1:
                            indice_seleccion_inicial_local = indice_seleccion_inicial_local + 1
                            globals()['indice_seleccion_inicial'] = min(num_iniciales - 1, indice_seleccion_inicial_local)
                    elif evento.key == pygame.K_SPACE:
                        pokemon_elegido = INICIALES[indice_seleccion_inicial_local]
                        equipo_jugador.equipo.append(pokemon_elegido)
                        equipo_jugador.activo = pokemon_elegido
                        equipo_jugador.activo.ajustar_posicion_jugador()
                        estado_actual = ESTADO_MAPA
                        mensaje_batalla = f"¡Elegiste a **{pokemon_elegido.nombre}**! Comienza tu aventura."
                        contador_espera_mensaje = 0

                # ---- KO (salir a mapa) ----
                elif estado_actual == ESTADO_KO and evento.key == pygame.K_SPACE:
                    estado_actual = ESTADO_MAPA
                    pokemon_salvaje = None
                    contador_espera_mensaje = 0
                    detener_musica()

                # ---- MENÚ BATALLA ----
                elif estado_actual == ESTADO_BATALLA:
                    if evento.key == pygame.K_SPACE:
                        opcion_elegida = opciones_menu_batalla[indice_seleccion]
                        if opcion_elegida == "LUCHAR":
                            estado_actual = ESTADO_LUCHAR
                            indice_seleccion_ataque = 0
                        elif opcion_elegida == "POKÉMON":
                            estado_actual = ESTADO_MENU_CAMBIO
                            indice_seleccion_cambio = 0
                            opciones_menu_cambio = [p.nombre for p in equipo_jugador.equipo]
                        elif opcion_elegida == "HUIR":
                            if random.random() < 0.5:
                                estado_actual = ESTADO_MAPA
                                indice_seleccion = 0
                                detener_musica()
                            else:
                                mensaje_batalla = "¡No puedes escapar!"
                                sub_estado_pelea = 1
                                estado_actual = ESTADO_PELEA
                                contador_espera_mensaje = 0
                        elif opcion_elegida == "MOCHILA":
                            equipo_jugador.activo.curar_hp(20)
                            mensaje_batalla = f"¡**{equipo_jugador.activo.nombre}** usó una Poción y curó 20 HP!"
                            sub_estado_pelea = 1
                            estado_actual = ESTADO_PELEA
                            contador_espera_mensaje = 0
                    elif evento.key == pygame.K_LEFT:
                        if indice_seleccion in [1, 3]: indice_seleccion -= 1
                    elif evento.key == pygame.K_RIGHT:
                        if indice_seleccion in [0, 2]: indice_seleccion += 1
                    elif evento.key == pygame.K_UP:
                        if indice_seleccion in [2, 3]: indice_seleccion -= 2
                    elif evento.key == pygame.K_DOWN:
                        if indice_seleccion in [0, 1]: indice_seleccion += 2

                # ---- LUCHAR ----
                elif estado_actual == ESTADO_LUCHAR:
                    if equipo_jugador.activo and equipo_jugador.activo.movimientos:
                        movs = equipo_jugador.activo.movimientos
                        num_movs = len(movs)
                        if evento.key == pygame.K_LEFT:
                            if indice_seleccion_ataque % 2 == 1: indice_seleccion_ataque -= 1
                        elif evento.key == pygame.K_RIGHT:
                            if indice_seleccion_ataque % 2 == 0 and indice_seleccion_ataque + 1 < num_movs:
                                indice_seleccion_ataque += 1
                        elif evento.key == pygame.K_UP:
                            if indice_seleccion_ataque >= 2: indice_seleccion_ataque -= 2
                        elif evento.key == pygame.K_DOWN:
                            if indice_seleccion_ataque + 2 < num_movs: indice_seleccion_ataque += 2
                        elif evento.key == pygame.K_ESCAPE:
                            estado_actual = ESTADO_BATALLA
                        elif evento.key == pygame.K_SPACE:
                            movimiento_jugador = movs[indice_seleccion_ataque]
                            puede_atacar, mensaje_impedimento = equipo_jugador.activo.puede_actuar()
                            if not puede_atacar:
                                mensaje_batalla = mensaje_impedimento
                                estado_actual = ESTADO_PELEA
                                sub_estado_pelea = 0
                                contador_espera_mensaje = 0
                            else:
                                atacante_animacion = equipo_jugador.activo
                                defensor_animacion = pokemon_salvaje
                                frames_animacion = 0
                                temblor_frames = 0
                                estado_actual = ESTADO_ATAQUE_ANIMACION

                # ---- CAMBIO ----
                elif estado_actual == ESTADO_MENU_CAMBIO:
                    num_pokemon = len(equipo_jugador.equipo)
                    if evento.key == pygame.K_UP and indice_seleccion_cambio > 0:
                        indice_seleccion_cambio -= 1
                    elif evento.key == pygame.K_DOWN and indice_seleccion_cambio < num_pokemon - 1:
                        indice_seleccion_cambio += 1
                    elif evento.key == pygame.K_ESCAPE:
                        if equipo_jugador.activo and equipo_jugador.activo.current_hp > 0:
                            estado_actual = ESTADO_BATALLA
                            indice_seleccion = 1
                        else:
                            mensaje_batalla = "¡Debes elegir un Pokémon para luchar!"
                            estado_actual = ESTADO_PELEA
                            sub_estado_pelea = 2
                            contador_espera_mensaje = 0
                    elif evento.key == pygame.K_SPACE:
                        nuevo_pokemon_obj, exitoso, mensaje = equipo_jugador.preparar_cambio(indice_seleccion_cambio)
                        if exitoso:
                            nuevo_pokemon_obj.estado = None
                            nuevo_pokemon_obj.turnos_estado = 0
                            pokemon_entrante = nuevo_pokemon_obj
                            mensaje_batalla = mensaje
                            frames_animacion_cambio = 0
                            estado_actual = ESTADO_RETIRADA
                        else:
                            mensaje_batalla = mensaje
                            estado_actual = ESTADO_PELEA
                            sub_estado_pelea = 2
                            contador_espera_mensaje = 0

                # ---- CONTINUAR MENSAJE ----
                elif estado_actual == ESTADO_PELEA and evento.key == pygame.K_SPACE:
                    if sub_estado_pelea == 2:
                        estado_actual = ESTADO_BATALLA
                        indice_seleccion = 0
                    else:
                        contador_espera_mensaje = CONTEO_MENSAJE_AUTO + 1

                elif estado_actual == ESTADO_DAÑO_ANIMACION and frames_reduccion >= MAX_FRAMES_REDUCCION and evento.key == pygame.K_SPACE:
                    if defensor_animacion == pokemon_salvaje:
                        estado_actual = ESTADO_PELEA
                        sub_estado_pelea = 0
                    elif defensor_animacion == equipo_jugador.activo:
                        estado_actual = ESTADO_PELEA
                        sub_estado_pelea = 1
                    contador_espera_mensaje = 0

        # ---- 5.2 LÓGICA DEL JUEGO (ACTUALIZACIÓN) ----
        teclas = pygame.key.get_pressed()

        if estado_actual == ESTADO_MAPA:
            if equipo_jugador.activo and pokemon_salvaje is None:
                pass
            # actualiza entrenador y posibilidad de encuentro
            batalla_iniciada = entrenador.update(teclas, zonas_colision, zonas_hierba)
            if batalla_iniciada:
                pokemon_salvaje = generar_pokemon_salvaje()
                estado_actual = ESTADO_BATALLA
                pokemon_salvaje.current_hp = pokemon_salvaje.max_hp
                pokemon_salvaje.current_hp_animado = pokemon_salvaje.max_hp
                pokemon_salvaje.estado = None
                pokemon_salvaje.turnos_estado = 0
                mensaje_batalla = f"¡Un **{pokemon_salvaje.nombre}** salvaje Nv.{pokemon_salvaje.nivel} apareció!"
                contador_espera_mensaje = 0
                reproducir_musica_batalla()

        elif estado_actual == ESTADO_PELEA and sub_estado_pelea in [0, 1]:
            contador_espera_mensaje += 1
            if contador_espera_mensaje >= CONTEO_MENSAJE_AUTO:
                if sub_estado_pelea == 0:
                    # Lógica después del ataque del Jugador
                    if pokemon_salvaje.current_hp == 0:
                        sub_estado_pelea = 99
                        exp_ganada = int(pokemon_salvaje.exp_base * pokemon_salvaje.nivel / 7)
                        subio_nivel = equipo_jugador.activo.ganar_exp(exp_ganada)
                        reproducir_sonido_ko()
                        mensaje_batalla += f" ¡**{pokemon_salvaje.nombre}** se debilitó! **{equipo_jugador.activo.nombre}** gana {exp_ganada} EXP."
                        if subio_nivel: mensaje_batalla += f" ¡**{equipo_jugador.activo.nombre}** subió a Nv. {equipo_jugador.activo.nivel}!"
                        estado_actual = ESTADO_KO
                    else:
                        sub_estado_pelea = 1
                        puede_atacar, mensaje_impedimento = pokemon_salvaje.puede_actuar()
                        if not puede_atacar:
                            mensaje_batalla = mensaje_impedimento
                            sub_estado_pelea = 1
                        else:
                            atacante_animacion = pokemon_salvaje
                            defensor_animacion = equipo_jugador.activo
                            frames_animacion = 0
                            temblor_frames = 0
                            estado_actual = ESTADO_ATAQUE_ANIMACION

                elif sub_estado_pelea == 1:
                    ko_jugador = equipo_jugador.activo.current_hp == 0
                    if ko_jugador:
                        mensaje_batalla += f" ¡**{equipo_jugador.activo.nombre}** se debilitó!"
                        reproducir_sonido_ko()
                        todos_ko = all(p.current_hp == 0 for p in equipo_jugador.equipo)
                        if todos_ko:
                            sub_estado_pelea = 99
                            estado_actual = ESTADO_KO
                        else:
                            sub_estado_pelea = 98
                            mensaje_batalla += " ¡Debes cambiar de Pokémon!"
                            estado_actual = ESTADO_MENU_CAMBIO
                            indice_seleccion_cambio = 0
                            opciones_menu_cambio = [p.nombre for p in equipo_jugador.equipo]
                        contador_espera_mensaje = 0
                        continue

                    # daño de quemadura jugador
                    if equipo_jugador.activo.estado == 'Quemado':
                        dano_quemadura = max(1, equipo_jugador.activo.max_hp // 16)
                        equipo_jugador.activo.recibir_dano(dano_quemadura)
                        mensaje_batalla += f" ¡**{equipo_jugador.activo.nombre}** sufre daño de la quemadura!"
                        equipo_jugador.activo.current_hp_animado = equipo_jugador.activo.current_hp
                        if equipo_jugador.activo.current_hp == 0:
                            todos_ko = all(p.current_hp == 0 for p in equipo_jugador.equipo)
                            if todos_ko:
                                sub_estado_pelea = 99; estado_actual = ESTADO_KO
                            else:
                                sub_estado_pelea = 98; estado_actual = ESTADO_MENU_CAMBIO; indice_seleccion_cambio = 0; opciones_menu_cambio = [p.nombre for p in equipo_jugador.equipo]
                            mensaje_batalla += f" ¡**{equipo_jugador.activo.nombre}** se debilitó por la quemadura!"
                            contador_espera_mensaje = 0
                            continue

                    # daño de quemadura enemigo
                    if equipo_jugador.activo.current_hp > 0 and pokemon_salvaje.estado == 'Quemado':
                        dano_quemadura = max(1, pokemon_salvaje.max_hp // 16)
                        pokemon_salvaje.recibir_dano(dano_quemadura)
                        mensaje_batalla += f" ¡**{pokemon_salvaje.nombre}** sufre daño de la quemadura!"
                        pokemon_salvaje.current_hp_animado = pokemon_salvaje.current_hp
                        if pokemon_salvaje.current_hp == 0:
                            sub_estado_pelea = 99
                            exp_ganada = int(pokemon_salvaje.exp_base * pokemon_salvaje.nivel / 7)
                            subio_nivel = equipo_jugador.activo.ganar_exp(exp_ganada)
                            mensaje_batalla += f" ¡**{pokemon_salvaje.nombre}** se debilitó por la quemadura! Gana {exp_ganada} EXP."
                            if subio_nivel: mensaje_batalla += f" ¡**{equipo_jugador.activo.nombre}** subió a Nv. {equipo_jugador.activo.nivel}!"
                            estado_actual = ESTADO_KO
                            contador_espera_mensaje = 0
                            continue

                    if sub_estado_pelea == 1:
                        sub_estado_pelea = 2

                if sub_estado_pelea not in [99, 98]:
                    contador_espera_mensaje = 0

        elif estado_actual == ESTADO_RETIRADA:
            if frames_animacion_cambio < MAX_FRAMES_CAMBIO:
                velocidad_y = (ALTO - equipo_jugador.activo.rect.y) / (MAX_FRAMES_CAMBIO - frames_animacion_cambio + 0.001)
                equipo_jugador.activo.rect.y += int(velocidad_y) + 1
                frames_animacion_cambio += 1
            else:
                mensaje_batalla = equipo_jugador.realizar_cambio(pokemon_entrante)
                frames_animacion_cambio = 0
                equipo_jugador.activo.rect.x = equipo_jugador.activo.pos_entrada[0]
                equipo_jugador.activo.rect.y = equipo_jugador.activo.pos_entrada[1]
                estado_actual = ESTADO_ENTRADA

        elif estado_actual == ESTADO_ENTRADA:
            if frames_animacion_cambio < MAX_FRAMES_CAMBIO:
                pos_final_y = equipo_jugador.activo.pos_original[1]
                distancia_y = equipo_jugador.activo.rect.y - pos_final_y
                velocidad_y = distancia_y / (MAX_FRAMES_CAMBIO - frames_animacion_cambio + 0.001)
                equipo_jugador.activo.rect.y -= int(velocidad_y) + 1
                frames_animacion_cambio += 1
            else:
                equipo_jugador.activo.rect.y = equipo_jugador.activo.pos_original[1]
                estado_actual = ESTADO_PELEA
                sub_estado_pelea = 1
                contador_espera_mensaje = 0

        elif estado_actual == ESTADO_ATAQUE_ANIMACION:
            if frames_animacion < MAX_FRAMES_ATAQUE:
                if frames_animacion < MAX_FRAMES_ATAQUE // 3:
                    if atacante_animacion == equipo_jugador.activo: atacante_animacion.rect.x += 15
                    else: atacante_animacion.rect.x -= 15
                elif frames_animacion == MAX_FRAMES_ATAQUE // 3:
                    temblor_frames = 6
                elif frames_animacion >= MAX_FRAMES_ATAQUE // 3 * 2:
                    if atacante_animacion == equipo_jugador.activo: atacante_animacion.rect.x -= 7
                    else: atacante_animacion.rect.x += 7
                frames_animacion += 1
            else:
                # restablecer
                try:
                    atacante_animacion.rect.x = atacante_animacion.pos_original[0]
                    atacante_animacion.rect.y = atacante_animacion.pos_original[1]
                except Exception:
                    pass

                # calcular daño
                dano = 0
                mensaje_efectividad = ""
                mensaje_estado = ""
                if atacante_animacion == equipo_jugador.activo:
                    dano, mensaje_efectividad, mensaje_estado = calcular_dano(equipo_jugador.activo, pokemon_salvaje, movimiento_jugador)
                    if dano > 0:
                        hp_inicial = pokemon_salvaje.current_hp
                        pokemon_salvaje.recibir_dano(dano)
                        hp_final = pokemon_salvaje.current_hp
                        defensor_animacion = pokemon_salvaje
                    mensaje_batalla = f"¡**{equipo_jugador.activo.nombre}** usó **{movimiento_jugador.nombre}**!"
                    if mensaje_efectividad: mensaje_batalla += f" {mensaje_efectividad}"
                    if mensaje_estado: mensaje_batalla += f" {mensaje_estado}"
                else:
                    movimientos_poderosos = [m for m in pokemon_salvaje.movimientos if m.poder > 0 or m.efecto_estado]
                    if movimientos_poderosos: movimiento_enemigo = random.choice(movimientos_poderosos)
                    else: movimiento_enemigo = pokemon_salvaje.movimientos[0]
                    dano, mensaje_efectividad, mensaje_estado = calcular_dano(pokemon_salvaje, equipo_jugador.activo, movimiento_enemigo)
                    if dano > 0:
                        equipo_jugador.activo.current_hp_animado = equipo_jugador.activo.current_hp
                        hp_inicial = equipo_jugador.activo.current_hp
                        equipo_jugador.activo.recibir_dano(dano)
                        hp_final = equipo_jugador.activo.current_hp
                        defensor_animacion = equipo_jugador.activo
                    mensaje_batalla = f"**{pokemon_salvaje.nombre}** usó **{movimiento_enemigo.nombre}**."
                    if mensaje_efectividad: mensaje_batalla += f" {mensaje_efectividad}"
                    if mensaje_estado: mensaje_batalla += f" {mensaje_estado}"

                if dano > 0:
                    frames_reduccion = 0
                    estado_actual = ESTADO_DAÑO_ANIMACION
                else:
                    estado_actual = ESTADO_PELEA
                    if atacante_animacion == equipo_jugador.activo: sub_estado_pelea = 0
                    else: sub_estado_pelea = 1

            # temblor defensor
            if temblor_frames > 0 and defensor_animacion:
                if temblor_frames % 2 == 0: defensor_animacion.rect.x += 5
                else: defensor_animacion.rect.x -= 5
                temblor_frames -= 1
            if temblor_frames == 0 and defensor_animacion:
                try:
                    defensor_animacion.rect.x = defensor_animacion.pos_original[0]
                except Exception:
                    pass

        elif estado_actual == ESTADO_DAÑO_ANIMACION:
            if frames_reduccion < MAX_FRAMES_REDUCCION:
                ratio = frames_reduccion / MAX_FRAMES_REDUCCION
                hp_actual_temporal = hp_inicial + (hp_final - hp_inicial) * ratio
                if defensor_animacion:
                    defensor_animacion.current_hp_animado = int(hp_actual_temporal)
                frames_reduccion += 1
            else:
                if defensor_animacion:
                    defensor_animacion.current_hp_animado = defensor_animacion.current_hp

        # ---- 5.3 DIBUJO (RENDER) ----
        # limpieza de pantalla
        if estado_actual == ESTADO_ELEGIR_INICIAL:
            VENTANA.fill(GRIS_FONDO)
            # fondo inicial (centrado)
            x_bulbasaur = ANCHO // 2 - FONDO_INICIAL_IMG.get_width() // 2
            VENTANA.blit(FONDO_INICIAL_IMG, (max(0, x_bulbasaur), 20))

            # cuadro inferior estilo GBA
            pygame.draw.rect(VENTANA, GRIS_GBA, (0, ALTO - 150, ANCHO, 150), 0)
            pygame.draw.rect(VENTANA, NEGRO, (0, ALTO - 150, ANCHO, 150), 3)
            dibujar_texto(VENTANA, "¡Bienvenido! Elige tu Pokémon Inicial:", NEGRO, 20, ALTO - 120)
            dibujar_texto(VENTANA, "Usa [IZQUIERDA]/[DERECHA] y [ESPACIO] para elegir.", NEGRO, 20, ALTO - 80)

            x_base = 100; y_base = 250
            for i, p in enumerate(INICIALES):
                ancho_opcion = 180; alto_opcion = 150
                x_opcion = x_base + i * 200
                y_opcion = y_base

                color_fondo = GRIS_GBA if i == indice_seleccion_inicial_local else BLANCO
                pygame.draw.rect(VENTANA, color_fondo, (x_opcion - 5, y_opcion - 5, ancho_opcion + 10, alto_opcion + 10), 0, border_radius=10)
                pygame.draw.rect(VENTANA, NEGRO, (x_opcion - 5, y_opcion - 5, ancho_opcion + 10, alto_opcion + 10), 3, border_radius=10)

                if hasattr(p, 'image') and p.image:
                    pokemon_img = p.image
                    x_img = x_opcion + ancho_opcion // 2 - pokemon_img.get_width() // 2
                    y_img = y_opcion + 10
                    VENTANA.blit(pokemon_img, (x_img, y_img))

                nombre_ancho = FUENTE_JUEGO.size(p.nombre)[0]
                dibujar_texto(VENTANA, p.nombre, NEGRO, x_opcion + ancho_opcion // 2 - nombre_ancho // 2, y_opcion + alto_opcion - 25)

        elif estado_actual == ESTADO_MAPA:
            VENTANA.fill(VERDE_MAPA)
            # dibujar hierba y colisiones
            for zona in zonas_hierba:
                pygame.draw.rect(VENTANA, VERDE_HIERBA, zona)
            for zona in zonas_colision:
                pygame.draw.rect(VENTANA, NEGRO, zona, 5)

            # dibujar sprites (entrenador)
            grupo_sprites.draw(VENTANA)

            # cuadro info
            pygame.draw.rect(VENTANA, BLANCO, (20, 20, 300, 60), 0, border_radius=5)
            pygame.draw.rect(VENTANA, NEGRO, (20, 20, 300, 60), 2, border_radius=5)
            dibujar_texto(VENTANA, "Explorando la Ruta 1", NEGRO, 30, 30)
            if equipo_jugador.activo:
                dibujar_texto(VENTANA, f"Activo: **{equipo_jugador.activo.nombre}**", NEGRO, 30, 55)

            if mensaje_batalla and contador_espera_mensaje < 120:
                pygame.draw.rect(VENTANA, GRIS_GBA, (0, ALTO - 60, ANCHO, 60), 0)
                pygame.draw.rect(VENTANA, NEGRO, (0, ALTO - 60, ANCHO, 60), 2)
                dibujar_texto(VENTANA, mensaje_batalla, NEGRO, 20, ALTO - 40)
                contador_espera_mensaje += 1
            elif contador_espera_mensaje >= 120:
                mensaje_batalla = ""
                contador_espera_mensaje = 0

            # MARCADOR DEBUG: círculo rojo en el centro para verificar render
            pygame.draw.circle(VENTANA, ROJO, (ANCHO // 2, ALTO // 2), 6)

        elif estado_actual in [ESTADO_BATALLA, ESTADO_LUCHAR, ESTADO_PELEA, ESTADO_KO,
                              ESTADO_ATAQUE_ANIMACION, ESTADO_DAÑO_ANIMACION, ESTADO_MENU_CAMBIO,
                              ESTADO_RETIRADA, ESTADO_ENTRADA]:
            # fondo batalla
            try:
                VENTANA.blit(FONDO_BATALLA, (0, 0))
            except Exception:
                VENTANA.fill((80, 80, 120))

            # sombras / plataformas
            pygame.draw.ellipse(VENTANA, (150, 100, 50), (ANCHO - 250, ALTO // 2 - 50, 200, 30))
            pygame.draw.ellipse(VENTANA, (150, 100, 50), (20, ALTO - 200, 300, 50))

            if pokemon_salvaje and equipo_jugador.activo:
                # asegurarse de que las posiciones existan
                try:
                    VENTANA.blit(equipo_jugador.activo.image, equipo_jugador.activo.rect)
                    VENTANA.blit(pokemon_salvaje.image, pokemon_salvaje.rect)
                except Exception:
                    pass

                dibujar_caja_estado(VENTANA, pokemon_salvaje, es_jugador=False)
                dibujar_caja_estado(VENTANA, equipo_jugador.activo, es_jugador=True)

            cuadro_y = ALTO - 150
            pygame.draw.rect(VENTANA, GRIS_GBA, (0, cuadro_y, ANCHO, 150), 0)
            pygame.draw.rect(VENTANA, NEGRO, (0, cuadro_y, ANCHO, 150), 3)

            if estado_actual == ESTADO_BATALLA:
                pygame.draw.rect(VENTANA, BLANCO, (10, ALTO - 140, 420, 130), 0)
                pygame.draw.rect(VENTANA, NEGRO, (10, ALTO - 140, 420, 130), 3)
                if equipo_jugador.activo:
                    dibujar_texto(VENTANA, f"¿Qué hará **{equipo_jugador.activo.nombre}**?", NEGRO, 20, ALTO - 120)

                x_inicio_texto = 450; y_inicio_texto = ALTO - 100
                for i, opcion in enumerate(opciones_menu_batalla):
                    x = x_inicio_texto + (i % 2) * 150; y = y_inicio_texto + (i // 2) * 40
                    color = NEGRO
                    if i == indice_seleccion:
                        color = (200, 0, 0)
                        dibujar_texto(VENTANA, "►", color, x - 25, y)
                    dibujar_texto(VENTANA, opcion, color, x, y)

            elif estado_actual == ESTADO_LUCHAR:
                pygame.draw.rect(VENTANA, BLANCO, (10, ALTO - 140, 250, 130), 0)
                pygame.draw.rect(VENTANA, NEGRO, (10, ALTO - 140, 250, 130), 3)
                if equipo_jugador.activo:
                    tipo_mov = equipo_jugador.activo.movimientos[indice_seleccion_ataque].tipo
                    dibujar_texto(VENTANA, f"TIPO: {tipo_mov}", NEGRO, 20, ALTO - 120)
                dibujar_texto(VENTANA, f"[ESC] Volver", NEGRO, 20, ALTO - 40)
                x_inicio_ataque = 280; y_inicio_ataque = ALTO - 100
                if equipo_jugador.activo:
                    for i, mov in enumerate(equipo_jugador.activo.movimientos):
                        x = x_inicio_ataque + (i % 2) * 250; y = y_inicio_ataque + (i // 2) * 40
                        color = NEGRO
                        if i == indice_seleccion_ataque:
                            color = (200, 0, 0)
                            dibujar_texto(VENTANA, "►", color, x - 25, y)
                        dibujar_texto(VENTANA, mov.nombre, color, x, y)

            elif estado_actual == ESTADO_MENU_CAMBIO:
                dibujar_texto(VENTANA, f"Elige un Pokémon:", NEGRO, 20, ALTO - 120)
                dibujar_texto(VENTANA, f"[ESC] Volver", NEGRO, 600, ALTO - 40)
                x_base = 30; y_base = ALTO - 90
                for i, p in enumerate(equipo_jugador.equipo):
                    texto = f"{p.nombre} Nv.{p.nivel} ({p.current_hp}/{p.max_hp})"
                    color = NEGRO
                    if p.current_hp == 0: color = ROJO
                    if i == indice_seleccion_cambio:
                        color = (200, 0, 0)
                        dibujar_texto(VENTANA, "►", color, x_base, y_base + i*25)
                    dibujar_texto(VENTANA, texto, color, x_base + 30, y_base + i*25)

            elif estado_actual in [ESTADO_PELEA, ESTADO_DAÑO_ANIMACION, ESTADO_RETIRADA, ESTADO_ENTRADA, ESTADO_ATAQUE_ANIMACION, ESTADO_KO]:
                dibujar_texto(VENTANA, mensaje_batalla, NEGRO, 20, ALTO - 120)
                if estado_actual == ESTADO_PELEA and sub_estado_pelea in [0, 1, 2]:
                    dibujar_texto(VENTANA, "Presiona [ESPACIO]", NEGRO, 550, ALTO - 40)

        # actualizar pantalla
        pygame.display.flip()
        RELOJ.tick(60)

# -------------------------
# 9. DIBUJO DE CAJA DE ESTADO (se dejó parecido al original)
# -------------------------
def dibujar_caja_estado(superficie, pokemon, es_jugador):
    ancho_caja = 300
    alto_caja = 80
    if es_jugador:
        x_caja = ANCHO - ancho_caja - 40
        y_caja = ALTO - 220
    else:
        x_caja = 20
        y_caja = 40

    pygame.draw.rect(superficie, BLANCO, (x_caja, y_caja, ancho_caja, alto_caja), 0, border_radius=5)
    pygame.draw.rect(superficie, NEGRO, (x_caja, y_caja, ancho_caja, alto_caja), 2, border_radius=5)

    x_nombre = x_caja + 20
    y_nombre = y_caja + 10
    dibujar_texto(superficie, f"{pokemon.nombre}", NEGRO, x_nombre, y_nombre)

    x_offset_nivel = 180
    if pokemon.estado == 'Paralizado':
        estado_texto = "PAR"; color_estado = AMARILLO_PAR
    elif pokemon.estado == 'Quemado':
        estado_texto = "QUE"; color_estado = NARANJA_QUEMADO
    elif pokemon.estado == 'Dormido':
        estado_texto = "DOR"; color_estado = AZUL_DORMIDO
    else:
        estado_texto = None

    if estado_texto:
        pygame.draw.rect(superficie, color_estado, (x_nombre + 100, y_nombre, 40, 20), 0, border_radius=3)
        pygame.draw.rect(superficie, NEGRO, (x_nombre + 100, y_nombre, 40, 20), 1, border_radius=3)
        dibujar_texto(superficie, estado_texto, NEGRO, x_nombre + 105, y_nombre + 1)
        x_offset_nivel = 225

    dibujar_texto(superficie, f"Nv. {int(pokemon.nivel)}", NEGRO, x_nombre + x_offset_nivel, y_nombre)

    x_barra_hp = x_caja + 100
    y_barra_hp = y_caja + 40
    ancho_barra = 150
    alto_barra = 10

    pygame.draw.rect(superficie, NEGRO, (x_barra_hp - 1, y_barra_hp - 1, ancho_barra + 2, alto_barra + 2))
    pygame.draw.rect(superficie, ROJO, (x_barra_hp, y_barra_hp, ancho_barra, alto_barra))

    ancho_verde = int((pokemon.current_hp_animado / max(1, pokemon.max_hp)) * ancho_barra)
    color_barra = (0, 200, 0)
    if ancho_verde < ancho_barra * 0.5: color_barra = (255, 200, 0)
    if ancho_verde < ancho_barra * 0.2: color_barra = ROJO

    pygame.draw.rect(superficie, color_barra, (x_barra_hp, y_barra_hp, ancho_verde, alto_barra))
    pygame.draw.rect(superficie, NEGRO, (x_barra_hp - 30, y_barra_hp, 25, alto_barra), 1)
    pygame.draw.rect(superficie, (255, 255, 0), (x_barra_hp - 29, y_barra_hp + 1, 23, alto_barra - 2))
    fuente_pequena = pygame.font.Font(None, 18)
    texto_hp = fuente_pequena.render("HP", True, NEGRO)
    superficie.blit(texto_hp, (x_barra_hp - 25, y_barra_hp + 1))

    if es_jugador:
        hp_texto = f"{int(pokemon.current_hp_animado)}/{pokemon.max_hp}"
        dibujar_texto(superficie, hp_texto, NEGRO, x_caja + 180, y_caja + 55)


# -------------------------
# 10. EJECUCIÓN
# -------------------------
if __name__ == '__main__':
    try:
        jugar()
    finally:
        pygame.quit()
        sys.exit()
