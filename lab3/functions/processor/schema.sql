CREATE TABLE IF NOT EXISTS measurements (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    sensor_id VARCHAR(100) NOT NULL,
    sensor_type VARCHAR(30) NOT NULL,
    value DOUBLE NOT NULL,
    unit VARCHAR(20) NOT NULL,
    lat DOUBLE NOT NULL,
    lon DOUBLE NOT NULL,
    measured_at DATETIME(6) NOT NULL,
    is_anomaly BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE KEY uq_sensor_measurement (sensor_id, measured_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
