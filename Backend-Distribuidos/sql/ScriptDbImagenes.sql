-- Crear la base de datos
CREATE DATABASE BancoDeImagenes;

-- TABLA: Solicitud
CREATE TABLE Solicitud (
    id_solicitud SERIAL PRIMARY KEY,
    id_usuario INT NOT NULL,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    estado VARCHAR(50) NOT NULL
);
COMMENT ON TABLE Solicitud IS 'Tabla que almacena las solicitudes realizadas por los usuarios';
COMMENT ON COLUMN Solicitud.id_solicitud IS 'Identificador único de la solicitud';
COMMENT ON COLUMN Solicitud.id_usuario IS 'Identificador del usuario que realizó la solicitud';
COMMENT ON COLUMN Solicitud.fecha_creacion IS 'Fecha y hora en la que se creó la solicitud';
COMMENT ON COLUMN Solicitud.estado IS 'Estado actual de la solicitud (ej: pendiente, procesada)';
CREATE INDEX idx_solicitud_usuario ON Solicitud(id_usuario);

-- TABLA: Imagen
CREATE TABLE Imagen (
    id_imagen SERIAL PRIMARY KEY,
    id_solicitud INT NOT NULL,
    nombre_archivo VARCHAR(255) NOT NULL,
    ruta_original VARCHAR(500) NOT NULL,
    fecha_recepcion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_conversion TIMESTAMP NULL,
    CONSTRAINT fk_imagen_solicitud FOREIGN KEY (id_solicitud)
        REFERENCES Solicitud(id_solicitud)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);
COMMENT ON TABLE Imagen IS 'Tabla que almacena las imágenes asociadas a solicitudes';
COMMENT ON COLUMN Imagen.id_imagen IS 'Identificador único de la imagen';
COMMENT ON COLUMN Imagen.id_solicitud IS 'Referencia a la solicitud asociada';
COMMENT ON COLUMN Imagen.nombre_archivo IS 'Nombre del archivo de la imagen';
COMMENT ON COLUMN Imagen.ruta_original IS 'Ruta donde se encuentra la imagen original';
COMMENT ON COLUMN Imagen.fecha_recepcion IS 'Fecha y hora en la que se recibió la imagen';
COMMENT ON COLUMN Imagen.fecha_conversion IS 'Fecha y hora en la que se convirtió la imagen';
CREATE INDEX idx_imagen_solicitud ON Imagen(id_solicitud);
CREATE INDEX idx_imagen_nombre ON Imagen(nombre_archivo);

-- TABLA: Transformacion
CREATE TABLE Transformacion (
    id_transformacion SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    descripcion TEXT
);
COMMENT ON TABLE Transformacion IS 'Tabla que define los tipos de transformaciones que se pueden aplicar a las imágenes';
COMMENT ON COLUMN Transformacion.id_transformacion IS 'Identificador único de la transformación';
COMMENT ON COLUMN Transformacion.nombre IS 'Nombre de la transformación (ej: escala de grises, redimensionar)';
COMMENT ON COLUMN Transformacion.descripcion IS 'Descripción detallada de la transformación';
CREATE INDEX idx_transformacion_nombre ON Transformacion(nombre);

-- TABLA: Imagen_Transformacion (N:M)
CREATE TABLE Imagen_Transformacion (
    id_imagen INT NOT NULL,
    id_transformacion INT NOT NULL,
    parametros TEXT,
    PRIMARY KEY (id_imagen, id_transformacion),
    CONSTRAINT fk_imgtrans_imagen FOREIGN KEY (id_imagen)
        REFERENCES Imagen(id_imagen)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_imgtrans_trans FOREIGN KEY (id_transformacion)
        REFERENCES Transformacion(id_transformacion)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);
COMMENT ON TABLE Imagen_Transformacion IS 'Tabla intermedia que relaciona imágenes con transformaciones aplicadas';
COMMENT ON COLUMN Imagen_Transformacion.id_imagen IS 'Referencia a la imagen';
COMMENT ON COLUMN Imagen_Transformacion.id_transformacion IS 'Referencia a la transformación aplicada';
COMMENT ON COLUMN Imagen_Transformacion.parametros IS 'Parámetros adicionales usados en la transformación';
CREATE INDEX idx_imgtrans_imagen ON Imagen_Transformacion(id_imagen);
CREATE INDEX idx_imgtrans_transformacion ON Imagen_Transformacion(id_transformacion);

-- TABLA: Nodo
CREATE TABLE Nodo (
    id_nodo SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    direccion_ip VARCHAR(50) NOT NULL,
    estado VARCHAR(50) NOT NULL
);
COMMENT ON TABLE Nodo IS 'Tabla que almacena la información de los nodos de procesamiento';
COMMENT ON COLUMN Nodo.id_nodo IS 'Identificador único del nodo';
COMMENT ON COLUMN Nodo.nombre IS 'Nombre asignado al nodo';
COMMENT ON COLUMN Nodo.direccion_ip IS 'Dirección IP del nodo';
COMMENT ON COLUMN Nodo.estado IS 'Estado actual del nodo (activo, inactivo, en mantenimiento)';
CREATE INDEX idx_nodo_nombre ON Nodo(nombre);
CREATE INDEX idx_nodo_ip ON Nodo(direccion_ip);

-- TABLA: Resultado
CREATE TABLE Resultado (
    id_resultado SERIAL PRIMARY KEY,
    id_imagen INT NOT NULL,
    id_nodo INT NOT NULL,
    ruta_resultado VARCHAR(500) NOT NULL,
    formato VARCHAR(50) NOT NULL,
    CONSTRAINT fk_resultado_imagen FOREIGN KEY (id_imagen)
        REFERENCES Imagen(id_imagen)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_resultado_nodo FOREIGN KEY (id_nodo)
        REFERENCES Nodo(id_nodo)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);
COMMENT ON TABLE Resultado IS 'Tabla que almacena los resultados de las transformaciones realizadas en imágenes';
COMMENT ON COLUMN Resultado.id_resultado IS 'Identificador único del resultado';
COMMENT ON COLUMN Resultado.id_imagen IS 'Referencia a la imagen procesada';
COMMENT ON COLUMN Resultado.id_nodo IS 'Referencia al nodo que procesó la imagen';
COMMENT ON COLUMN Resultado.ruta_resultado IS 'Ruta donde se almacena el resultado';
COMMENT ON COLUMN Resultado.formato IS 'Formato del resultado (ej: JPG, PNG)';
CREATE INDEX idx_resultado_imagen ON Resultado(id_imagen);
CREATE INDEX idx_resultado_nodo ON Resultado(id_nodo);

-- TABLA: Log
CREATE TABLE Log (
    id_log SERIAL PRIMARY KEY,
    id_solicitud INT NOT NULL,
    id_nodo INT NOT NULL,
    fecha TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    mensaje TEXT NOT NULL,
    CONSTRAINT fk_log_solicitud FOREIGN KEY (id_solicitud)
        REFERENCES Solicitud(id_solicitud)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_log_nodo FOREIGN KEY (id_nodo)
        REFERENCES Nodo(id_nodo)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);
COMMENT ON TABLE Log IS 'Tabla que registra las operaciones realizadas en el sistema';
COMMENT ON COLUMN Log.id_log IS 'Identificador único del log';
COMMENT ON COLUMN Log.id_solicitud IS 'Referencia a la solicitud relacionada con el evento';
COMMENT ON COLUMN Log.id_nodo IS 'Referencia al nodo relacionado con el evento';
COMMENT ON COLUMN Log.fecha IS 'Fecha y hora en que se registró el evento';
COMMENT ON COLUMN Log.mensaje IS 'Mensaje descriptivo del evento registrado';
CREATE INDEX idx_log_solicitud ON Log(id_solicitud);
CREATE INDEX idx_log_nodo ON Log(id_nodo);
