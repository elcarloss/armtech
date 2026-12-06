; ---------------------------------------------------------------------------
; ATRAPA — homebrew original de ARMTech para NES (mapper 0, 16 KB PRG, 8 KB CHR)
;
; Juego de reflejos: una cesta se mueve con las flechas y atrapa las manzanas
; que caen. Cada/manzana suma un punto, cada estrella dorada suma cinco. Hay
; tres vidas; al perderlas aparece GAME OVER y se reinicia con START.
;
; Todo el código y los gráficos son originales de ARMTech (dominio público
; dentro del proyecto), por lo que el sitio puede distribuirlos sin problemas
; de licencia. El emulador que lo ejecuta en el navegador es jsNES (Apache-2.0).
;
; Uso:  python3 scripts/build_nes_roms.py
; ---------------------------------------------------------------------------

.define PPUCTRL   $2000
.define PPUMASK   $2001
.define PPUSTATUS $2002
.define OAMADDR   $2003
.define PPUDATA   $2007
.define APU       $4015
.define PAD       $4016

.define zp_puntero_lo $00
.define zp_puntero_hi $01
.define zp_jugador_x  $02
.define zp_jugador_y  $03
.define zp_item_x     $04
.define zp_item_y     $05
.define zp_item_vel   $06
.define zp_item_tipo  $07
.define zp_puntos_lo  $08
.define zp_puntos_hi  $09
.define zp_vidas      $0A
.define zp_estado     $0B
.define zp_pad        $10
.define zp_dirty      $11
.define zp_snd_timer  $12
.define zp_rng        $13
.define zp_col        $14
.define zp_fila       $15
.define zp_dir_lo     $16
.define zp_dir_hi     $17
.define zp_temp       $18
.define zp_temp2      $19

.define TILE_PALA      $01
.define TILE_MANZANA   $02
.define TILE_ESTRELLA  $03
.define TILE_FONDO     $04
.define TILE_PALA_DER  $05
.define TILE_CORAZON   $42
.define TILE_ESPACIO   $00
.define DIGITOS        $10
.define LETRAS         $20

.define JUGADOR_Y      $E0
.define JUGADOR_MIN    $08
.define JUGADOR_MAX    $EC
.define ITEM_Y_INICIO  $10
.define COLISION_Y     $D8

.define ESTADO_JUGANDO   $00
.define ESTADO_FIN       $01

; ---------------------------------------------------------------------------
; Reinicio
; ---------------------------------------------------------------------------
RESET:
        sei
        cld
        lda #$00
        sta APU                       ; desactiva las IRQ del APU
        ldx #$40
        stx APU
        ldx #$FF
        txs
        jsr esperar_vblank
        jsr esperar_vblank

        ; limpiar RAM
        lda #$00
        ldx #$00
limpiar:
        sta $0000,X
        sta $0100,X
        sta $0300,X
        sta $0400,X
        sta $0500,X
        sta $0600,X
        sta $0700,X
        inx
        bne limpiar

        ; paleta (en NES la paleta sólo se escribe por $2006/$2007)
        lda #<paleta
        sta zp_puntero_lo
        lda #>paleta
        sta zp_puntero_hi
        lda #$3F
        sta $2006
        lda #$00
        sta $2006
        ldx #$00
        ldy #$00
paleta_loop:
        lda (zp_puntero_lo),Y
        sta PPUDATA
        inx
        iny
        cpy #$20
        bne paleta_loop

        ; fondo: 4 páginas de tiles (1024 bytes = nametable + atributos)
        lda #$20
        sta $2006
        lda #$00
        sta $2006
        ldx #$04
fondo_pagina:
        ldy #$00
        lda #TILE_FONDO
fondo_bucle:
        sta PPUDATA
        iny
        bne fondo_bucle
        dex
        bne fondo_pagina

        ; tabla de atributos a cero (paleta 0 en toda la pantalla)
        lda #$23
        sta $2006
        lda #$C0
        sta $2006
        ldx #$40
atributos:
        lda #$00
        sta PPUDATA
        dex
        bne atributos

        ; rótulos fijos
        lda #<txt_puntos
        sta zp_puntero_lo
        lda #>txt_puntos
        sta zp_puntero_hi
        lda #$02
        ldx #$01
        jsr escribir_texto

        lda #<txt_vidas
        sta zp_puntero_lo
        lda #>txt_vidas
        sta zp_puntero_hi
        lda #$10
        ldx #$01
        jsr escribir_texto

        lda #<txt_titulo
        sta zp_puntero_lo
        lda #>txt_titulo
        sta zp_puntero_hi
        lda #$0C
        ldx #$04
        jsr escribir_texto

        lda #<txt_firma
        sta zp_puntero_lo
        lda #>txt_firma
        sta zp_puntero_hi
        lda #$08
        ldx #$06
        jsr escribir_texto

        ; activar NMI y renderizado
        jsr restablecer_scroll
        lda #$80
        sta PPUCTRL
        lda #$1E
        sta PPUMASK

        jsr iniciar_juego

bucle:
        jmp bucle

; ---------------------------------------------------------------------------
; IRQ: no lo usamos, sólo hay que devolver el control
; ---------------------------------------------------------------------------
IRQ:
        rti

; ---------------------------------------------------------------------------
; Espera dos vertical blanks
; ---------------------------------------------------------------------------
esperar_vblank:
        bit PPUSTATUS
        bpl esperar_vblank
        rts

; ---------------------------------------------------------------------------
; NMI: lógica, sprites, HUD y sonido
; ---------------------------------------------------------------------------
NMI:
        pha
        txa
        pha
        tya
        pha

        jsr leer_pad
        jsr logica_juego
        jsr construir_oam
        jsr oam_dma
        jsr actualizar_hud
        jsr manage_sonido
        jsr restablecer_scroll

        pla
        tay
        pla
        tax
        pla
        rti

; ---------------------------------------------------------------------------
; Lee el mando. Bit 7 = A, 6 = B, 5 = Select, 4 = Start, 3-0 = cruces.
; Ojo: jsNES (el emulador que usamos en el navegador) devuelve 1 = pulsado,
; al revés que el hardware real, así que aquí NO se invierte el valor.
; ---------------------------------------------------------------------------
leer_pad:
        lda #$01
        sta PAD
        lda #$00
        sta PAD
        ldx #$08
        lda #$00
        sta zp_pad
leer_bucle:
        lda PAD
        lsr a
        rol zp_pad
        dex
        bne leer_bucle
        rts

; ---------------------------------------------------------------------------
; Lógica del juego
; ---------------------------------------------------------------------------
logica_juego:
        lda zp_estado
        bne juego_fin

        ; movimiento de la cesta
        lda zp_pad
        and #$01
        bne mover_derecha
        lda zp_pad
        and #$02
        beq mover_fin
mover_izquierda:
        lda zp_jugador_x
        sec
        sbc #$02
        sta zp_jugador_x
        cmp #JUGADOR_MIN
        bcs mover_fin
        lda #JUGADOR_MIN
        sta zp_jugador_x
        jmp mover_fin
mover_derecha:
        lda zp_jugador_x
        clc
        adc #$02
        sta zp_jugador_x
        cmp #JUGADOR_MAX
        bcc mover_fin
        lda #JUGADOR_MAX
        sta zp_jugador_x
mover_fin:

        ; caída del objeto
        lda zp_item_vel
        clc
        adc zp_item_y
        sta zp_item_y

        ; ¿toca la cesta?
        lda zp_item_y
        cmp #COLISION_Y
        bcc colision_fin
        lda zp_item_x
        clc
        adc #$04
        cmp zp_jugador_x
        bcc colision_fin
        lda zp_jugador_x
        clc
        adc #$12
        cmp zp_item_x
        bcc colision_fin

        ; atrapado
        jsr sumar_puntos
        jsr sonido_bueno
        jsr generar_item
        jmp logica_fin

colision_fin:
        ; ¿se pasó de largo?
        lda zp_item_y
        cmp #JUGADOR_Y
        bcc logica_fin
        jsr perder_vida
        jsr sonido_malo
        jsr generar_item
logica_fin:
        rts

; ---------------------------------------------------------------------------
; Juego terminado: START reinicia
; ---------------------------------------------------------------------------
juego_fin:
        lda zp_pad
        and #$10
        beq logica_fin
        jsr iniciar_juego
        rts

; ---------------------------------------------------------------------------
; Suma puntos (1 por manzana, 5 por estrella)
; ---------------------------------------------------------------------------
sumar_puntos:
        lda zp_item_tipo
        bne puntos_oro
        lda #$01
        jmp puntos_suma
puntos_oro:
        lda #$05
puntos_suma:
        clc
        adc zp_puntos_lo
        sta zp_puntos_lo
        bcc puntos_ok
        inc zp_puntos_hi
puntos_ok:
        lda #$01
        sta zp_dirty
        rts

; ---------------------------------------------------------------------------
; Pierde una vida
; ---------------------------------------------------------------------------
perder_vida:
        lda zp_vidas
        sec
        sbc #$01
        sta zp_vidas
        bne perder_sigue
        lda #ESTADO_FIN
        sta zp_estado
        jsr dibujar_fin
        rts
perder_sigue:
        lda #$02
        sta zp_dirty
        rts

; ---------------------------------------------------------------------------
; Genera el siguiente objeto que cae
; ---------------------------------------------------------------------------
generar_item:
        lda zp_rng
        asl a
        bcc rng_ok
        eor #$2D
rng_ok:
        sta zp_rng
        lda zp_rng
        and #$7F
        clc
        adc #$10
        sta zp_item_x
        lda #ITEM_Y_INICIO
        sta zp_item_y

        ; velocidad según la puntuación
        lda zp_puntos_lo
        cmp #$10
        bcc vel_baja
        lda #$03
        sta zp_item_vel
        jmp vel_ok
vel_baja:
        lda zp_puntos_lo
        cmp #$08
        bcc vel_una
        lda #$02
        sta zp_item_vel
        jmp vel_ok
vel_una:
        lda #$01
        sta zp_item_vel
vel_ok:

        ; tipo de objeto
        lda zp_rng
        and #$07
        cmp #$07
        bne item_normal
        lda #$01
        sta zp_item_tipo
        rts
item_normal:
        lda #$00
        sta zp_item_tipo
        rts

; ---------------------------------------------------------------------------
; Prepara el OAM: cesta (2 sprites) y objeto
; ---------------------------------------------------------------------------
; OAM: cada sprite son 4 bytes -> Y, tile, atributos, X
construir_oam:
        ; cesta (sprite 0): mitad izquierda, paleta 0 (naranja)
        lda #JUGADOR_Y
        sta $0200
        lda #TILE_PALA
        sta $0201
        lda #$00
        sta $0202
        lda zp_jugador_x
        sta $0203

        ; cesta (sprite 2): mitad derecha, paleta 0
        lda #JUGADOR_Y
        sta $0208
        lda #TILE_PALA_DER
        sta $0209
        lda #$00
        sta $020A
        lda zp_jugador_x
        clc
        adc #$08
        sta $020B

        ; objeto que cae (sprite 1): paleta 1 (manzana) o 2 (estrella)
        lda zp_item_y
        sta $0204
        lda zp_item_tipo
        beq oam_manzana
        lda #TILE_ESTRELLA
        jmp oam_tile
oam_manzana:
        lda #TILE_MANZANA
oam_tile:
        sta $0205
        lda zp_item_tipo
        beq oam_paleta1
        lda #$02                 ; estrella: paleta 2 (amarillo)
        jmp oam_paleta_fin
oam_paleta1:
        lda #$01                 ; manzana: paleta 1 (rojo)
oam_paleta_fin:
        sta $0206
        lda zp_item_x
        sta $0207

        ; limpiar el resto de los sprites
        ldx #$0C
        lda #$F0
oam_limpiar:
        sta $0200,X
        inx
        inx
        inx
        inx
        cpx #$00
        bne oam_limpiar
        rts

; ---------------------------------------------------------------------------
; Copia el buffer OAM a la PPU (sólo durante vblank)
; ---------------------------------------------------------------------------
oam_dma:
        lda #$00
        sta OAMADDR
        lda #$02
        sta $4014
        rts

; ---------------------------------------------------------------------------
; HUD: marcadores sucios
; ---------------------------------------------------------------------------
actualizar_hud:
        lda zp_dirty
        and #$01
        beq hud_sin_puntos
        jsr dibujar_puntos
        lda zp_dirty
        and #$01
        sta zp_dirty
hud_sin_puntos:
        lda zp_dirty
        and #$02
        beq hud_fin
        jsr dibujar_vidas
        lda zp_dirty
        and #$02
        sta zp_dirty
hud_fin:
        rts

; ---------------------------------------------------------------------------
; Escribe la puntuación en tres dígitos
; ---------------------------------------------------------------------------
dibujar_puntos:
        lda zp_puntos_lo
        sta zp_temp
        lda zp_puntos_hi
        sta zp_temp2

        lda #$00
        sta zp_dir_lo
centenas:
        lda zp_temp
        cmp #$64
        bcc centenas_fin
        lda zp_temp
        sec
        sbc #$64
        sta zp_temp
        inc zp_dir_lo
        lda zp_dir_lo
        cmp #$0A
        bcc centenas
centenas_fin:

        lda #$00
        sta zp_dir_hi
decenas:
        lda zp_temp
        cmp #$0A
        bcc decenas_fin
        lda zp_temp
        sec
        sbc #$0A
        sta zp_temp
        inc zp_dir_hi
        lda zp_dir_hi
        cmp #$0A
        bcc decenas
decenas_fin:

        lda zp_dir_lo
        clc
        adc #DIGITOS
        sta $0300
        lda zp_dir_hi
        clc
        adc #DIGITOS
        sta $0301
        lda zp_temp
        clc
        adc #DIGITOS
        sta $0302
        lda #$00
        sta $0303

        lda #$00
        sta zp_puntero_lo
        lda #$03
        sta zp_puntero_hi
        lda #$0A
        ldx #$01
        jsr escribir_texto
        rts

; ---------------------------------------------------------------------------
; Escribe los corazones de las vidas
; ---------------------------------------------------------------------------
dibujar_vidas:
        ldx #$00
        ldy #$00
vidas_bucle:
        cpy zp_vidas
        bcc vidas_tiene
        lda #TILE_ESPACIO
        jmp vidas_fin
vidas_tiene:
        lda #TILE_CORAZON
vidas_fin:
        sta $0310,X
        inx
        iny
        cpy #$04
        bne vidas_bucle
        lda #$00
        sta $0314

        lda #$10
        sta zp_puntero_lo
        lda #$03
        sta zp_puntero_hi
        lda #$15
        ldx #$01
        jsr escribir_texto
        rts

; ---------------------------------------------------------------------------
; Escribe "GAME OVER" y "PULSA START"
; ---------------------------------------------------------------------------
dibujar_fin:
        lda #<txt_fin
        sta zp_puntero_lo
        lda #>txt_fin
        sta zp_puntero_hi
        lda #$0A
        ldx #$12
        jsr escribir_texto

        lda #<txt_pulsa
        sta zp_puntero_lo
        lda #>txt_pulsa
        sta zp_puntero_hi
        lda #$09
        ldx #$14
        jsr escribir_texto
        rts

; ---------------------------------------------------------------------------
; Borra los textos de fin de partida
; ---------------------------------------------------------------------------
borrar_fin:
        lda #<txt_espacios
        sta zp_puntero_lo
        lda #>txt_espacios
        sta zp_puntero_hi
        lda #$0A
        ldx #$12
        jsr escribir_texto

        lda #<txt_espacios
        sta zp_puntero_lo
        lda #>txt_espacios
        sta zp_puntero_hi
        lda #$09
        ldx #$14
        jsr escribir_texto
        rts

; ---------------------------------------------------------------------------
; Arranque de partida
; ---------------------------------------------------------------------------
iniciar_juego:
        lda #$00
        sta zp_puntos_lo
        sta zp_puntos_hi
        sta zp_estado
        lda #$03
        sta zp_vidas
        lda #$80
        sta zp_jugador_x
        lda #$03
        sta zp_dirty
        jsr generar_item
        jsr borrar_fin
        jsr dibujar_puntos
        jsr dibujar_vidas
        rts

; ---------------------------------------------------------------------------
; Escribe una cadena de tiles en la pantalla.
; Entrada: A = columna, X = fila, $00/$01 = puntero a la cadena (terminada en 0)
; ---------------------------------------------------------------------------
escribir_texto:
        sta zp_col
        stx zp_fila
        txa
        asl a
        asl a
        asl a
        asl a
        asl a                     ; fila * 32
        clc
        adc zp_col
        sta zp_dir_lo
        lda #$20
        adc #$00
        sta zp_dir_hi
        lda zp_dir_hi
        sta $2006
        lda zp_dir_lo
        sta $2006
        ldy #$00
texto_bucle:
        lda (zp_puntero_lo),Y
        sta PPUDATA
        iny
        lda (zp_puntero_lo),Y
        beq texto_fin
        jmp texto_bucle
texto_fin:
        rts

; ---------------------------------------------------------------------------
; Devuelve el scroll al origen. Las escrituras a $2006 mueven el cursor de
; VRAM y con él el scroll, así que al terminar de escribir en pantalla hay
; que devolverlo a la esquina superior izquierda.
; ---------------------------------------------------------------------------
restablecer_scroll:
        lda #$20
        sta $2006
        lda #$00
        sta $2006
        ; scroll a cero: primero X, luego Y
        lda #$00
        sta $2005
        sta $2005
        rts

; ---------------------------------------------------------------------------
; Sonido: canal de pulso 1
; ---------------------------------------------------------------------------
sonido_bueno:
        lda #$A8
        ldx #$00
        jmp sonar

sonido_malo:
        lda #$FB
        ldx #$01

sonar:
        sta $4002
        stx $4001
        lda #$0F
        sta $4000
        lda #$30
        sta $4004
        lda APU
        ora #$01
        sta APU
        lda #$18
        sta zp_snd_timer
        rts

manage_sonido:
        lda zp_snd_timer
        beq sonido_fin
        dec zp_snd_timer
        bne sonido_fin
        lda APU
        and #$FE
        sta APU
sonido_fin:
        rts

; ---------------------------------------------------------------------------
; Datos
; ---------------------------------------------------------------------------
; Paleta. En la NES cada color es un índice de 4 bits; con jsNES:
;   $0F negro   $30 blanco   $21 naranja   $11 rojo
;   $2C amarillo $2A verde    $28 cian
; Fondo: negro de base y texto/puntos en blanco.
; Sprites: paleta 0 = cesta (naranja), 1 = manzana (rojo), 2 = estrella (amarillo).
paleta:
        .byte $0F, $30, $21, $11     ; fondo, paleta 0
        .byte $0F, $30, $21, $11     ; fondo, paleta 1
        .byte $0F, $30, $21, $11     ; fondo, paleta 2
        .byte $0F, $30, $21, $11     ; fondo, paleta 3
        .byte $0F, $21, $11, $2C     ; sprites, paleta 0 (cesta)
        .byte $0F, $11, $2C, $30     ; sprites, paleta 1 (manzana)
        .byte $0F, $2C, $30, $21     ; sprites, paleta 2 (estrella)
        .byte $0F, $30, $21, $11     ; sprites, paleta 3

txt_puntos:
        .text "PUNTOS"
txt_vidas:
        .text "VIDAS"
txt_titulo:
        .text "ATRAPA"
txt_firma:
        .text "ARMTECH HOME"
txt_fin:
        .text "GAME OVER"
txt_pulsa:
        .text "PULSA START"
txt_espacios:
        .text "            "
