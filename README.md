# catalogfilms-api

## Descripción general

`catalogfilms-api` es una **API REST construida con FastAPI** que implementa funcionalidades del dominio *Catalog Films*.

La aplicación **consume y extiende** un framework interno llamado **`pegasus_framework`**, el cual provee infraestructura, patrones arquitectónicos y módulos de negocio reutilizables.

---

## Stack tecnológico

- Python 3.x
- FastAPI
- Pydantic
- SQLAlchemy ORM
- MySQL / PostgreSQL
- pegasus_framework

---

## Arquitectura general

El sistema está compuesto por dos capas claramente separadas:

catalogfilms-api (Aplicación)
↓
pegasus_framework (Framework)


Regla fundamental:

> La aplicación depende del framework.  
> El framework no conoce ni depende de la aplicación.

---

## Flujo de una request
```text
Request HTTP  
↓  
FastAPI Endpoints (catalogfilms-api)  
↓  
Schemas HTTP (Pydantic)  
↓  
Servicios de negocio (framework o app)  
↓  
Unit of Work  
↓  
Repositories  
↓  
SQLAlchemy ORM  
↓  
Base de Datos  
```


---

## Separación de responsabilidades

### Endpoints

- Definen el contrato HTTP.
- Orquestan dependencias.
- Traducen errores de dominio a HTTP.

No contienen lógica de negocio ni acceso a datos.

---

### Schemas HTTP

- Validan inputs.
- Serializan outputs.
- Representan contratos externos.

---

### Servicios de negocio

- Implementan reglas de negocio.
- Pueden vivir en:
  - `pegasus_framework` (negocio reusable, ej. users)
  - `catalogfilms-api` (negocio específico, ej. movies, genres)

---

### Unit of Work y Repositories

- Una Unit of Work por request.
- Una sesión por Unit of Work.
- Acceso a datos encapsulado en repositorios.
- Commit y rollback centralizados.

---

## Override y extensibilidad

La aplicación puede extender o reemplazar componentes del framework mediante un mecanismo explícito de override.

Este mecanismo:

- No modifica el framework.
- Permite customización futura.
- Mantiene la arquitectura estable.

---

## Estructura del proyecto (simplificada)

```text
app/  
├── api/  
│ └── v1/  
│ ├── endpoints/  
│ └── schemas/  
├── core/  
│ └── services/ # negocio propio  
├── overrides/  
└── scripts/  
```



---

## Documentación adicional

Las decisiones arquitectónicas, patrones utilizados y reglas de dependencia están documentadas en **ARCHITECTURE.md**.

