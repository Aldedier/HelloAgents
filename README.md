# Dividir cuenta en COP

Aplicación de terminal escrita en Python que usa únicamente la biblioteca estándar. Los montos se representan internamente como enteros de centavos para evitar operaciones con `float`.

## Uso

Desde la carpeta del proyecto:

```text
python -m dividir_cuenta 60000 Ana Luis Marta
```

La salida es:

```text
Ana: $20.000 COP
Luis: $20.000 COP
Marta: $20.000 COP
Total distribuido: $60.000 COP
```

El reparto se equilibra en centavos. Los centavos sobrantes se asignan a las primeras personas, en el orden indicado:

```text
python -m dividir_cuenta 100000 Ana Luis Marta
```

```text
Ana: $33.333,34 COP
Luis: $33.333,33 COP
Marta: $33.333,33 COP
Total distribuido: $100.000 COP
```

Se aceptan montos enteros (`12500`, `12.500`) y montos con hasta dos decimales (`12500.50`, `12.500,50`). Cuando se usa el punto como separador de miles, el primer grupo debe tener de una a tres cifras y los grupos siguientes deben tener tres. Los centavos se muestran con coma decimal. Para nombres con espacios, use comillas.

## Pruebas

```text
python -m unittest
```
