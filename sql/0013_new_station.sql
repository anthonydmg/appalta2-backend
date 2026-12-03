INSERT INTO stations (

    station_code,
    name,
    mac_address,
    secret_key

)
VALUES

(
    'EST004-PALTAS',
    'ESTACIÓN 4',
    'AA:BB:CC:DD:EE:04',
    encode(gen_random_bytes(32), 'hex')
);


INSERT INTO station_sensors (

    station_id,
    sensor_id

)
SELECT

    st.id,
    s.id

FROM stations st

CROSS JOIN sensors s

WHERE

    st.station_code = 'EST004-PALTAS'

AND

    s.sensor_code IN (

        'ambient_temperature',
        'ambient_humidity',
        'atmospheric_pressure',
        'soil_temperature',
        'soil_moisture',
        'soil_ph'

    );