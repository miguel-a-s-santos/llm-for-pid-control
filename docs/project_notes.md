### 1. Título tentativo

**Desarrollo de un modelo de lenguaje para la supervisión y optimización del ajuste de controladores PID.**

### 2. Problema y motivación

El ajuste de los parámetros de controladores PID (proporcional, integral y derivativo) es una tarea fundamental en los sistemas de control automático. Sin embargo, encontrar valores adecuados para estos parámetros puede requerir conocimientos especializados, pruebas sucesivas y un análisis cuidadoso de la respuesta del sistema.

Se propone investigar el uso de modelos de lenguaje (LLM) como herramientas de supervisión inteligente, capaces de interpretar el comportamiento de un sistema controlado, identificar problemas en su respuesta y recomendar modificaciones en los parámetros del controlador. La motivación principal es explorar cómo las capacidades de interpretación y razonamiento de estos modelos pueden complementar los métodos tradicionales de ajuste y facilitar la optimización de sistemas de control.

### 3. Pregunta central

¿En qué medida un modelo de lenguaje puede supervisar el proceso de ajuste de un controlador PID, identificando deficiencias en la respuesta del sistema y proponiendo modificaciones en sus parámetros para mejorar el desempeño del control?

### 4. Relación con la materia

El proyecto involucra conceptos de sistemas de control automático, especialmente el control en lazo cerrado, la respuesta temporal de sistemas dinámicos y el funcionamiento de controladores PID. También se utilizarán conceptos relacionados con la estabilidad, el error en estado estacionario, el sobreimpulso y el tiempo de establecimiento.

Además, se aplicarán conocimientos de inteligencia artificial, procesamiento de información y modelos de lenguaje, integrándolos con los fundamentos matemáticos del control para desarrollar un mecanismo de supervisión y recomendación de ajustes.

### 5. Plan y alcance

Inicialmente, se realizará una revisión bibliográfica sobre controladores PID, métodos tradicionales de ajuste y aplicaciones de modelos de lenguaje en sistemas de control.

A continuación, se desarrollará un entorno de simulación utilizando Python, en el que se implementará un sistema dinámico controlado por un PID. Se recopilarán datos de su respuesta temporal, como el error, el sobreimpulso, el tiempo de establecimiento y el tiempo de subida.

Posteriormente, se integrará un modelo de lenguaje que recibirá estos datos y tendrá la función de analizar el comportamiento del sistema y recomendar modificaciones en los parámetros \(K_p\), \(K_i\) y \(K_d\).

Finalmente, se realizarán pruebas comparativas entre el ajuste convencional del controlador y las recomendaciones generadas por el modelo de lenguaje. Se observará la calidad de las recomendaciones, la estabilidad del sistema y las mejoras obtenidas en sus métricas de desempeño.

El alcance inicial se limitará a simulaciones computacionales, sin necesidad de implementar el sistema en un proceso físico real.

### 6. Fuentes iniciales

1. ÅSTRÖM, Karl J.; HÄGGLUND, Tore. *Advanced PID Control*. 2006. ISA – The Instrumentation, Systems and Automation Society.

2. WEN, He; ROBERTS, James; ZAIDI, Abdulhamid; MCLEOD, Alister. *An experiment of using a large language model to control a water tank system*. Computers & Chemical Engineering, v. 211, 2026. DOI: https://doi.org/10.1016/j.compchemeng.2026.109656

3. *Agentic AI for Real-Time Adaptive PID Control of a Servo Motor*. Actuators, v. 14, n. 9, 2025. DOI: https://doi.org/10.3390/act14090459