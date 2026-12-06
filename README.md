# Modulación AM para un sensor de nivel de agua

Actividad formativa 4 de Señales y Sistemas. Se simula la lectura periódica
de nivel en un depósito agitado, se transmite por AM y se mide la respuesta
en cuatro escenarios. Los datos son sintéticos.

## Ejecución

Requiere Python 3.10 o superior. Desde la carpeta del proyecto:

```bash
python -m pip install -r requirements.txt
python nivel_am.py
```

Se generan cuatro PNG y un CSV en `resultados/`. Descomprime el archivo ZIP y
sube su contenido a la raíz del repositorio GitHub para compartir el proyecto.

## Modelo del enlace

El mensaje m(t) contiene una oscilación de 5 Hz de peso 0.8 y una ondulación
de 15 Hz de peso 0.2. El nivel es 120 + 30m(t), en centímetros.
La señal s(t) = [1 + 0.65m(t)] cos(2π·1200t) se muestrea a 16 kHz durante 2 s.
La FFT unilateral tiene separación de 0.5 Hz. Los pares de bandas aparecen
en 1200 ± 5 Hz y 1200 ± 15 Hz, con un ancho de banda ideal de 30 Hz.

| Escenario | Modelo | Efecto |
|---|---|---|
| Limpia | y = s | Portadora y dos pares de bandas laterales |
| Ruido | y = s + n | Ruido blanco gaussiano a 14 dB de SNR y piso espectral elevado |
| Atenuación | y = 0.35s | Caída uniforme de 9.12 dB |
| Distorsión | y = s + 0.22s² | Asimetría, componente continua y segundo armónico |

La SNR compara RMS de la señal limpia con RMS del ruido. El nivel relativo
compara RMS de la salida completa con RMS de la señal limpia. El segundo
armónico se reporta como 100 veces la relación de amplitud FFT entre los
bins de 2400 y 1200 Hz. En ruido, ese cociente también recoge la contribución
aleatoria del bin de 2400 Hz. El script comprueba la SNR, la ganancia, las
bandas laterales y la amplitud teórica del segundo armónico.
