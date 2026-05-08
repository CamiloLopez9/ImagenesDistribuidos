-- Crear la base de datos
CREATE DATABASE Usuarios;


-- ============================================
-- Tabla: Rol
-- ============================================
CREATE TABLE UsuarioRol (
    id_rol SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    descripcion VARCHAR(255)
);

COMMENT ON TABLE usuariorol IS 'Tabla que almacena los roles que pueden tener los usuarios';
COMMENT ON COLUMN usuariorol.id_rol IS 'Identificador único del rol';
COMMENT ON COLUMN usuariorol.nombre IS 'Nombre único del rol';
COMMENT ON COLUMN usuariorol.descripcion IS 'Descripción del rol';

-- ============================================
-- Tabla: UsuarioAuth
-- ============================================
CREATE TABLE UsuarioAuth (
    id_usuario SERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    salt VARCHAR(255) NOT NULL,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT NOW(),
    ultimo_login TIMESTAMP,
    estado VARCHAR(50) NOT NULL DEFAULT 'activo',
    id_rol INT NOT NULL,  -- FK hacia UsuarioRol
    CONSTRAINT fk_usuario_rol FOREIGN KEY (id_rol) 
        REFERENCES UsuarioRol(id_rol) ON DELETE RESTRICT
);

COMMENT ON TABLE usuarioauth IS 'Tabla que almacena las credenciales y datos de autenticación de los usuarios';
COMMENT ON COLUMN usuarioauth.id_usuario IS 'Identificador único del usuario';
COMMENT ON COLUMN usuarioauth.username IS 'Nombre de usuario único';
COMMENT ON COLUMN usuarioauth.email IS 'Correo electrónico único';
COMMENT ON COLUMN usuarioauth.password_hash IS 'Hash de la contraseña del usuario';
COMMENT ON COLUMN usuarioauth.salt IS 'Valor salt usado para fortalecer la seguridad de la contraseña';
COMMENT ON COLUMN usuarioauth.fecha_creacion IS 'Fecha en que se creó el registro del usuario';
COMMENT ON COLUMN usuarioauth.ultimo_login IS 'Última vez que el usuario inició sesión';
COMMENT ON COLUMN usuarioauth.estado IS 'Estado actual del usuario (activo, inactivo, bloqueado, etc.)';
COMMENT ON COLUMN usuarioauth.id_rol IS 'Rol asignado al usuario (FK a UsuarioRol)';

INSERT INTO public.usuariorol
(id_rol, nombre, descripcion)
VALUES(1, 'Admin', 'Administrador con acceso total');

INSERT INTO public.usuarioauth
(id_usuario, username, email, password_hash, salt, fecha_creacion, ultimo_login, estado, id_rol)
VALUES(5, 'sergio', 'sergio@gmail.com', '$2b$12$oA.jQtEt5Dp.Gk2kFAW2UeAGfyOv.95dlMmlHmjv2hpWA5b4PJuF.', NULL, '2026-05-08 10:26:29.535', NULL, 'activo', 1);