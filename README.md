Menu inteligente

Descripción:

El proyecto general consiste en realizar un sistema que permita por parte del usuario la consulta de menús de comida saludable para X restaurante.

Menú Saludable (Descripción depurada usando chatGPT)

El sistema propone una herramienta llamada Menú Saludable Inteligente que permite generar opciones de almuerzo compuestas por una entrada, un plato fuerte (que incluye un carbohidrato, una carne y un elemento de origen vegetal) y un postre. El sistema debe ser capaz de construir todas las combinaciones posibles a partir de los alimentos almacenados en su base de conocimientos, y al mismo tiempo ofrecer una interfaz amigable que permita filtrar esas combinaciones usando criterios explícitos (por ejemplo: comidas vegetarianas, tipo de carne, con o sin postre, etc). Adicionalmente, el sistema debe admitir filtros por calorías: el usuario podrá indicar una cantidad mínima y/o una cantidad máxima de calorías totales del menú para limitar las opciones mostradas. Las opciones mostradas al final de la consulta deben ser suficientemente diferentes entre sí.

Momentos exactos para generar recomendaciones de menú:

	Recomendaciones de  menús se calculan inmediatamente cada vez que ocurre cualquiera de las siguientes acciones:
1.	El usuario selecciona o modifica filtros explícitos (tipo de carne, vegetarianismo, con/sin postre).
2.	El usuario introduce un rango de calorías (mínimo y/o máximo).
3.	El usuario selecciona uno o varios ingredientes específicos que desea incluir o evitar.

Solo se deben mostrar pocas opciones de filtros y deben ser suficientemente diferentes entre sí, como se mencionó anteriormente.

	Además, cuando el usuario acepta o rechaza un menú, el aprendizaje se actualiza en segundo paso y las reglas pueden recalibrarse inmediatamente (o tras acumular suficientes ejemplos). Es decir, la retroalimentación del usuario afecta a las recomendaciones futuras y, si se desea, a las próximas sugerencias en la misma sesión.

Más allá del filtrado clásico, el proyecto incorpora una capa de aprendizaje simbólico: el sistema aprende de las elecciones del usuario mediante inducción de reglas lógicas. Cada vez que el usuario acepta o rechaza un menú, o selecciona ingredientes o filtros, el sistema registra esos eventos como ejemplos positivos o negativos y utiliza un mecanismo de inducción de reglas para generar hipótesis que expliquen las preferencias observadas. Las reglas aprendidas se almacenan dinámicamente y se emplean para priorizar y recomendar menús en consultas posteriores.

Las recomendaciones se calculan de forma reactiva y contextual: cuando el usuario selecciona uno o varios ingredientes, elige un tipo de carne, activa/desactiva la opción de postre, define un rango de calorías (mínimo y/o máximo), Prolog consulta las reglas aprendidas y las preferencias registradas para priorizar y sugerir combinaciones que coincidan con los patrones detectados. Si aún no existen suficientes datos de interacción, el sistema mostrará combinaciones basadas únicamente en los filtros explícitos o, si se desea, en una selección aleatoria controlada. Con el tiempo, y a medida que aumente el historial de elecciones del usuario, las recomendaciones se ajustarán automáticamente y requerirán menos intervención del usuario para entregar resultados afines a sus gustos.

La interfaz, implementada en el lenguaje que prefiera el desarrollador, deberá comunicarse con Prolog para realizar las consultas, mostrar los menús filtrados y registrar la retroalimentación del usuario (aceptar/rechazar). Debe ofrecer controles claros para: elegir filtros (tipo de carne, vegetarianismo, con/sin postre, otros criterios), ingresar calorías mínimas y máximas, seleccionar ingredientes concretos, y aceptar o rechazar cada menú sugerido.


El presente documento se enfocará en la creación de menús saludables a partir de una base de datos de comidas con la información suficiente para relacionarlas entre sí y obtener los resultados deseados.

La selección de los hechos y reglas será definida por cada grupo programador. El sistema deberá contar con una base de datos de alimentos suficientemente grande para generar menús significativos.


Interfaz y experiencia de usuario:

La interfaz queda a criterio del grupo desarrolador. Se solicita que sea amigable y fácil de utilizar, por ejemplo con controles visibles para: filtros (checkboxes / dropdowns), ingreso numérico para calorías mínima y máxima (permitir vacío), selección de ingrediente(s) a incluir/excluir y botones para aceptar/rechazar cada menú mostrado/recomendado.

Puntos extra: 
Se otorgará un total de 10 puntos extra al desarrollo de una base de datos utilizando sqlite en vez de archivos de texto, para el almacenamiento de los hechos del programa. Las consultas no debe realizarse a nivel de base de datos si no a nivel de Prolog.

Notas:

-	Fecha de entrega: Lunes 3 de noviembre del 2025 antes de las 10:00 pm.
-	Se recomienda que se empiece a trabajar desde hoy.
-	Cualquier tipo de fraude será severamente castigado
-	La documentación tendrá el mismo formato de los otros proyectos, pero en esta documentación se solicita de manera especial explicar el algoritmo/técnica escogido e implementado para el aprendizaje simbólico a partir de historiales de búsquedas de menús saludables.
