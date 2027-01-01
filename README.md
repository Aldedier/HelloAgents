# Dividir cuenta en COP

Aplicación de terminal escrita en Python que usa únicamente la biblioteca estándar. Los montos se convierten a centavos enteros para evitar operaciones con `float`.

## Uso

Desde la carpeta del proyecto:

```text
python -m split_bill 60000 Ana Luis Marta
```

La salida es:

```text
Ana: $20.000 COP
Luis: $20.000 COP
Marta: $20.000 COP
Total distribuido: $60.000 COP
```

Si se divide un monto entero en pesos y sobran pesos, se asigna un peso adicional a cada una de las primeras personas, en el orden indicado:

```text
python -m split_bill 100000 Ana Luis Marta
```

```text
Ana: $33.334 COP
Luis: $33.333 COP
Marta: $33.333 COP
Total distribuido: $100.000 COP
```

Se aceptan montos enteros (`12500`, `12.500`) y montos con hasta dos decimales (`12500.50`, `12.500,50`). Los centavos se muestran con coma decimal. Los nombres se pasan como argumentos; para nombres con espacios, use comillas.

## Pruebas

```text
python -m unittest
```
