SELECT setval(
    pg_get_serial_sequence('branch', 'id'),
    COALESCE(MAX(id), 1),
    COALESCE(MAX(id) IS NOT NULL, false)
) FROM branch;

SELECT setval(
    pg_get_serial_sequence('city', 'id'),
    COALESCE(MAX(id), 1),
    COALESCE(MAX(id) IS NOT NULL, false)
) FROM city;

SELECT setval(
    pg_get_serial_sequence('customer', 'id'),
    COALESCE(MAX(id), 1),
    COALESCE(MAX(id) IS NOT NULL, false)
) FROM customer;

SELECT setval(
    pg_get_serial_sequence('department', 'id'),
    COALESCE(MAX(id), 1),
    COALESCE(MAX(id) IS NOT NULL, false)
) FROM department;

SELECT setval(
    pg_get_serial_sequence('district', 'id'),
    COALESCE(MAX(id), 1),
    COALESCE(MAX(id) IS NOT NULL, false)
) FROM district;

SELECT setval(
    pg_get_serial_sequence('employee', 'id'),
    COALESCE(MAX(id), 1),
    COALESCE(MAX(id) IS NOT NULL, false)
) FROM employee;

SELECT setval(
    pg_get_serial_sequence('marital_status', 'id'),
    COALESCE(MAX(id), 1),
    COALESCE(MAX(id) IS NOT NULL, false)
) FROM marital_status;

SELECT setval(
    pg_get_serial_sequence('product', 'id'),
    COALESCE(MAX(id), 1),
    COALESCE(MAX(id) IS NOT NULL, false)
) FROM product;

SELECT setval(
    pg_get_serial_sequence('product_group', 'id'),
    COALESCE(MAX(id), 1),
    COALESCE(MAX(id) IS NOT NULL, false)
) FROM product_group;

SELECT setval(
    pg_get_serial_sequence('sale', 'id'),
    COALESCE(MAX(id), 1),
    COALESCE(MAX(id) IS NOT NULL, false)
) FROM sale;

SELECT setval(
    pg_get_serial_sequence('sale_item', 'id'),
    COALESCE(MAX(id), 1),
    COALESCE(MAX(id) IS NOT NULL, false)
) FROM sale_item;

SELECT setval(
    pg_get_serial_sequence('state', 'id'),
    COALESCE(MAX(id), 1),
    COALESCE(MAX(id) IS NOT NULL, false)
) FROM state;

SELECT setval(
    pg_get_serial_sequence('supplier', 'id'),
    COALESCE(MAX(id), 1),
    COALESCE(MAX(id) IS NOT NULL, false)
) FROM supplier;

SELECT setval(
    pg_get_serial_sequence('zone', 'id'),
    COALESCE(MAX(id), 1),
    COALESCE(MAX(id) IS NOT NULL, false)
) FROM zone;
