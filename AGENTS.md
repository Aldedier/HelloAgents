# Split Bill COP

Aplicación de terminal en Python para dividir cuentas COP; el dinero se
representa como enteros de centavos.

Para coordinar el trabajo del proyecto, el agente principal de la sesión debe
delegar el plan y la coordinación al agente personalizado `orquestador`,
definido en `.codex/agents/orquestador.toml`, y supervisar su resultado. El
hilo raíz de Codex sigue siendo el agente principal de la sesión.

No hagas commit ni push salvo que el usuario lo solicite explícitamente.
