# Arquitectura de la aplicación

## 1. Visión general

El sistema está diseñado bajo una **arquitectura modular en capas**, inspirada en **Clean Architecture** y **Domain‑Driven Design (DDD)**, adaptada al ecosistema **FastAPI + SQLAlchemy**, y dividida explícitamente en **dos artefactos independientes**:

* **pegasus_framework** → Framework reutilizable
* **catalogfilms-api** → Aplicación concreta de negocio

La regla principal es:

> **El framework no conoce a la aplicación. La aplicación depende del framework.**

El flujo lógico completo de una request es el siguiente:

```
HTTP Request
   ↓
FastAPI Endpoint (Application)
   ↓
HTTP Schemas (Pydantic)
   ↓
Business Services (Framework)
   ↓
Unit of Work (Framework)
   ↓
Repositories (Framework)
   ↓
SQLAlchemy ORM
   ↓
Base de Datos
```

---

## 2. Separación por artefactos

### 2.1 pegasus_framework (Framework)

Responsabilidad:

* Proveer infraestructura reutilizable
* Encapsular reglas de negocio transversales
* Definir contratos de dominio estables

Contiene:

* Business modules (ej. `users`)
* Servicios de negocio
* Repositorios
* Unit of Work
* Infraestructura de DB
* Seguridad, auth y hashing
* Schemas técnicos reutilizables
* Wiring / bootstrap de dependencias

No contiene:

* Endpoints HTTP específicos de una aplicación
* Decisiones de ruteo
* Contratos HTTP particulares

---

### 2.2 catalogfilms-api (Aplicación)

Responsabilidad:

* Exponer una API HTTP concreta
* Definir contratos públicos (schemas)
* Orquestar módulos de negocio
* Aplicar customizaciones locales

Contiene:

* Endpoints FastAPI
* Schemas HTTP (Pydantic)
* Overrides de servicios del framework
* Módulos de negocio propios (`movies`, `genres`)

No contiene:

* Infraestructura transversal duplicada
* Lógica de negocio de `users`

---

## 3. Capas y responsabilidades

### 3.1 Endpoints (FastAPI – Application)

Responsabilidades:

* Exponer la API HTTP
* Invocar servicios de negocio
* Traducir errores a respuestas HTTP

Restricciones:

* No contienen lógica de negocio
* No acceden a la base de datos
* No instancian infraestructura

---

### 3.2 Schemas HTTP (Pydantic – Application)

Responsabilidades:

* Validar inputs HTTP
* Serializar outputs HTTP
* Definir el contrato público de la API

Nota importante:

> **Los schemas HTTP no son DTOs de negocio.**

Pueden existir estructuras similares entre aplicación y framework, pero cumplen roles distintos.

---

### 3.3 Servicios de negocio (Framework)

Responsabilidades:

* Implementar reglas de negocio
* Coordinar repositorios
* Ejecutar casos de uso

Características:

* No conocen HTTP
* No conocen FastAPI
* No conocen Pydantic HTTP
* Operan mediante Unit of Work

---

### 3.4 DTOs de negocio (Framework)

Responsabilidades:

* Transportar datos entre capas internas
* Definir inputs/outputs de servicios

Diferencia clave:

| Tipo        | Propósito        |
| ----------- | ---------------- |
| HTTP Schema | Contrato público |
| DTO negocio | Contrato interno |

---

### 3.5 Unit of Work (Framework)

Responsabilidades:

* Controlar la sesión de base de datos
* Garantizar atomicidad
* Ejecutar commit / rollback

Reglas:

* Una UoW por caso de uso
* Nadie ejecuta `commit()` fuera de la UoW

---

### 3.6 Repositories (Framework)

Responsabilidades:

* Encapsular acceso a datos
* Traducir operaciones de dominio a ORM
* Aislar SQLAlchemy del resto del sistema

Decisión explícita:

> **No existe un método `update()` explícito.**

Motivo:

* SQLAlchemy maneja identity map
* Las entidades obtenidas quedan attached
* El `commit()` ejecuta el `flush` automáticamente

---

### 3.7 SQLAlchemy ORM

Responsabilidades:

* Mapear entidades a tablas
* Trackear cambios
* Persistir estado

---

## 4. Overrides de aplicación

La aplicación puede **sobrescribir servicios del framework** mediante el mecanismo de overrides.

Ejemplo de uso:

* Logging adicional
* Validaciones extra
* Integraciones externas

Regla:

> El override **no modifica** el framework, solo lo extiende.

---

## 5. Flujo de una operación de actualización

1. Endpoint recibe request HTTP
2. Schema HTTP valida input
3. Se invoca servicio de negocio
4. El servicio abre una UoW
5. El repositorio obtiene la entidad
6. La entidad queda attached
7. El servicio modifica atributos
8. SQLAlchemy marca dirty
9. La UoW ejecuta commit → flush
10. Se persisten los cambios

---

## 6. Decisiones arquitectónicas explícitas

* No usar `session.commit()` fuera de la UoW
* No usar `update()` explícito en repositorios
* Separar DTOs de negocio y schemas HTTP
* El framework no define endpoints
* La aplicación no define infraestructura transversal

---

## 7. Beneficios del diseño

* Bajo acoplamiento
* Alta reutilización
* Testeo aislado
* Evolución segura del framework
* Aplicaciones livianas

---

## 8. Consideraciones futuras

* Versionado del framework
* Versionado de contratos HTTP
* CQRS
* Read models
* Event-driven extensions

---

## 9. Regla de oro

> **Todo lo que pueda vivir fuera de la aplicación, debe vivir en el framework.**
>
> **Todo lo que define el contrato con el mundo, vive en la aplicación.**

# 10. Registry vs Override (Regla de extensión del framework)

Este sistema define dos mecanismos explícitos y no intercambiables para extender y adaptar el framework desde una aplicación:

- **Registry**
- **Override**

Ambos existen para preservar la **dependencia unidireccional**:

- La aplicación depende del framework.
- El framework nunca depende de la aplicación.

Elegir correctamente entre *registry* y *override* es una **decisión arquitectónica**, no una preferencia de estilo.

---

## 10.1 Registry

Un **registry** es un mecanismo mediante el cual la aplicación registra explícitamente una implementación concreta de un concepto estructural que el framework necesita conocer para poder operar.

### Características

- Se ejecuta una única vez, durante el *bootstrap* de la aplicación.
- Es global y estable.
- No depende de FastAPI ni del ciclo de request.
- El framework consulta el registry cuando lo necesita (`get_*`).
- Define **qué es** el sistema, no **cómo se comporta**.

### Ejemplo

```python
# app/wiring/models/users.py

from pegasus_framework.auth.models.users.registry import register_user_model
from app.core.database.models.users import User

def register():
    register_user_model(User)
```

En este caso:

- El framework define el contrato `User`.
- La aplicación define la implementación concreta (`User` con SQLAlchemy).
- El framework no puede importar a la aplicación.
- La aplicación se auto-registra durante el *bootstrap*.

### Cuándo usar Registry

Usar **registry** cuando:

- El framework no puede funcionar sin esa implementación.
- Se trata de un tipo estructural, no de comportamiento.
- Es un contrato de dominio “duro”.
- Debe ser accesible desde cualquier capa del framework.
- No depende del request.

**Ejemplos típicos:**

- Modelos ORM principales (`User`, `Account`, `Tenant`).
- Identity provider.
- Event bus global.
- Permission resolver.
- Clock / Time provider global.

---

## 10.2 Override

Un **override** es un mecanismo mediante el cual la aplicación reemplaza un *provider* del framework que construye un componente de comportamiento, utilizando el sistema de dependencias de FastAPI.

### Características

- Se resuelve por request.
- Es dinámico.
- Usa `dependency_overrides`.
- No modifica el framework.
- Permite extender o decorar comportamiento.
- Define **cómo se comporta** el sistema, no **qué es**.

### Ejemplo

```python
app.dependency_overrides[get_user_service] = get_user_service_override
```

```python
# app/overrides/users.py

from pegasus_framework.wiring.bootstrap import get_user_service

def get_user_service_override():
    service = get_user_service()
    service.enable_extended_audit = True
    return service
```

### Cuándo usar Override

Usar **override** cuando:

- Se trata de comportamiento.
- Es un servicio o caso de uso.
- Puede variar por entorno.
- Depende del ciclo de request.
- Se quiere agregar logging, validaciones o integraciones.
- El framework no necesita saber que fue reemplazado.

**Ejemplos típicos:**

- Servicios de negocio.
- Clientes de APIs externas.
- Email sender.
- Cache adapter.
- Feature flags.

---

## 10.3 Qué NO debe hacerse

### No usar Registry para:

- Servicios de negocio.
- Repositorios.
- Unit of Work.
- Infraestructura *request-scoped*.

### No usar Override para:

- Entidades de dominio.
- Modelos ORM.
- Tipos base del framework.
- Contratos estructurales.

---

## 10.4 Regla de decisión

Ante cualquier duda, aplicar este árbol de decisión:

- ¿El framework puede funcionar sin esta implementación?
  - **No** → Registry
- ¿Es un tipo o una acción?
  - **Tipo** → Registry  
  - **Acción** → Override
- ¿Depende del request?
  - **Sí** → Override
- ¿Es global e invariante?
  - **Sí** → Registry

Si persiste la duda, la opción correcta suele ser **override**.

---

## 10.5 Responsabilidad del bootstrap de la aplicación

Todo uso de *registry* y *override* debe ejecutarse explícitamente en el *bootstrap* de la aplicación.

### Ejemplo

```python
def bootstrap_application(app: FastAPI) -> None:
    register_user_model()
    app.dependency_overrides[get_user_service] = get_user_service_override
```

### No se permiten:

- Imports con efectos secundarios.
- Registro implícito.
- Lógica de wiring fuera del *bootstrap*.

---

## 10.6 Regla final

- **Registry** define **qué ES** el sistema.
- **Override** define **cómo SE COMPORTA** el sistema.

Mantener esta distinción garantiza:

- Bajo acoplamiento.
- Extensibilidad segura.
- Testeo aislado.
- Evolución controlada del framework y de la aplicación.

# 11 # Database & Migration Ownership

## 11.1. Principio fundamental

La **base de datos y su evolución histórica pertenecen exclusivamente a la aplicación**, nunca al framework.

El framework puede definir contratos, abstracciones y helpers reutilizables, pero **no es dueño del schema real ni de sus migraciones**.

---

## 11.2. Qué representa Alembic en el sistema

Alembic no versiona modelos ni entidades de dominio.  
Alembic versiona **estados históricos concretos de una base de datos real**:

- tablas existentes
- columnas existentes
- constraints
- índices
- naming conventions
- decisiones irreversibles en el tiempo

Por definición, esto es **infraestructura operativa**, no una pieza reusable.

---

## 11.3. Regla de ownership

> **Alembic vive única y exclusivamente en la aplicación.**

Esto implica que:
- el directorio `alembic/` pertenece a la aplicación
- `env.py` pertenece a la aplicación
- `versions/` pertenece a la aplicación
- las migraciones reflejan decisiones del proyecto, no del framework

El framework **nunca** debe:
- incluir migraciones
- imponer versiones de schema
- asumir conocimiento del estado histórico de la DB

---

## 11.4. El rol del framework en modelos de base de datos

El framework puede definir:

- mixins reutilizables
- contratos abstractos
- campos comunes
- comportamiento compartido

Pero **nunca define tablas concretas**.

### Ejemplo válido en el framework

```python
class BaseUser:
    __abstract__ = True

    id = mapped_column(Integer, primary_key=True)
    email = mapped_column(String, unique=True)
```

Características:
- no define `__tablename__`
- no hereda de un `Base` concreto
- no genera tablas
- no participa directamente en Alembic

---

## 11.5. El rol de la aplicación

La aplicación es responsable de:

- definir el `Base` real de SQLAlchemy
- ser dueña del `MetaData`
- definir naming conventions
- componer entidades finales
- ejecutar y versionar migraciones

### Base de la aplicación

```python
class Base(DeclarativeBase):
    metadata = MetaData(...)
```

Este `Base` es el **único** que Alembic debe conocer.

---

## 11.6. Integración framework + aplicación

La aplicación compone entidades concretas combinando:

- su `Base`
- contratos abstractos del framework

```python
class User(Base, BaseUser):
    __tablename__ = "users"
    full_name = mapped_column(String)
```

Resultado:
- la tabla pertenece a la aplicación
- el framework aporta estructura
- Alembic ve el estado final completo

---

## 11.7. Configuración correcta de Alembic

En `env.py`:

```python
from app.core.database.base import Base
from app.core.database.models import *

target_metadata = Base.metadata
```

Regla absoluta:
> **Alembic nunca debe apuntar a un `Base` definido en el framework.**

---

## 11.8. Evolución del framework

Si el framework agrega o modifica campos abstractos:

- no se generan migraciones automáticamente
- la aplicación decide si adopta el cambio
- Alembic refleja solo lo que la aplicación materializa

Esto preserva:
- libertad evolutiva
- compatibilidad
- desacoplamiento real

---

## 11.9. Anti‑patrones (prohibidos)

❌ Alembic dentro del framework  
❌ Migraciones compartidas  
❌ `__tablename__` en modelos del framework  
❌ `Base.metadata` definido fuera de la aplicación  
❌ Autogenerate apuntando a metadata parcial  

---

## 11.10. Regla final

> **La aplicación es soberana sobre su base de datos.  
> El framework ofrece piezas; la aplicación toma decisiones.**

---
# 12. Arquitectura de la capa de servicios

## 12.1. Visión general

La capa de servicios representa el **Application Layer** del sistema y es responsable de:

- Implementar los casos de uso del negocio.
- Orquestar entidades, repositorios y unidades de trabajo mediante abstracciones.
- Aplicar reglas de negocio y políticas de la aplicación.
- Producir y consumir DTOs como mecanismo de intercambio de datos entre capas internas.

### 12.1.1. DTOs y resultados agregados

Los resultados agregados de negocio (por ejemplo: reports, summaries, analytics):

- **Siempre se modelan como DTOs** en la capa de servicios.
- No conocen ni dependen de HTTP, FastAPI ni de schemas de la API.
- Pueden ser reutilizados por distintos adaptadores de entrada (API, CLI, jobs, etc.).

La capa API es responsable de:

- Recibir requests HTTP mediante schemas específicos de la API.
- Mapear los DTOs retornados por la capa de servicios a schemas HTTP de response.
- Definir y versionar los contratos públicos expuestos a los clientes.

El flujo lógico completo de una request es el siguiente:
```text
HTTP Schema  →  DTO  →  Entity / Use Case  →  DTO  →  HTTP Response Schema
```
