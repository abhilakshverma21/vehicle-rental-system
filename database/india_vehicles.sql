-- Add 200 representative demo vehicles: 10 vehicles at each of 20 Indian
-- city depots. Prices are sample rental rates in INR per day, not live quotes.
-- Safe to run repeatedly: existing registration numbers are left untouched.
WITH cities(city_no, reg_prefix, location_name) AS (
    VALUES
      (1,'DL03','New Delhi'),       (2,'HR26','Gurugram'),
      (3,'UP16','Noida'),           (4,'MH05','Thane'),
      (5,'MH12','Pune'),            (6,'RJ14','Jaipur'),
      (7,'GJ01','Ahmedabad'),        (8,'GA03','Panaji'),
      (9,'KA03','Mysuru'),           (10,'TN01','Chennai'),
      (11,'KL07','Kochi'),           (12,'TS09','Hyderabad'),
      (13,'WB06','Kolkata'),         (14,'PB10','Ludhiana'),
      (15,'UK07','Dehradun'),        (16,'MP09','Indore'),
      (17,'BR01','Patna'),           (18,'OD02','Bhubaneswar'),
      (19,'AS01','Guwahati'),        (20,'CG04','Raipur')
), vehicle_specs(spec_no, brand, model, category, fuel, transmission, seats, price, deposit) AS (
    VALUES
      (1, 'Maruti Suzuki','WagonR',        'Hatchback','Petrol',   'Manual',    5, 1500, 4000),
      (2, 'Hyundai',      'Grand i10 Nios','Hatchback','Petrol',   'Automatic', 5, 1800, 5000),
      (3, 'Tata',         'Altroz',        'Hatchback','Diesel',   'Manual',    5, 1900, 5000),
      (4, 'Honda',        'Amaze',         'Sedan',    'Petrol',   'Automatic', 5, 2400, 7000),
      (5, 'Hyundai',      'Verna',         'Sedan',    'Diesel',   'Manual',    5, 2800, 8000),
      (6, 'Tata',         'Nexon',         'SUV',      'Petrol',   'Manual',    5, 3000, 9000),
      (7, 'Mahindra',     'XUV700',        'SUV',      'Diesel',   'Automatic', 7, 5200,15000),
      (8, 'Toyota',       'Innova Crysta', 'Van',      'Diesel',   'Manual',    7, 4200,12000),
      (9, 'Ather',        '450X',          'Bike',     'Electric', 'Automatic', 2,  650, 2000),
      (10,'TVS',          'Jupiter',       'Bike',     'Petrol',   'Automatic', 2,  450, 1500),
      (11,'Royal Enfield','Hunter 350',    'Bike',     'Petrol',   'Manual',    2,  800, 3000),
      (12,'Tata',         'Nexon EV',      'SUV',      'Electric', 'Automatic', 5, 3500,10000)
)
INSERT INTO vehicles
 (registration_number, brand, model, category_id, manufacturing_year,
  fuel_type, transmission, seating_capacity, rental_price_per_day,
  security_deposit, current_location, status)
SELECT c.reg_prefix || 'VR' || LPAD((((g.n - 1) % 10) + 1)::text, 4, '0'),
       s.brand, s.model, cat.category_id, 2020 + (g.n % 7),
       s.fuel, s.transmission, s.seats, s.price, s.deposit,
       c.location_name || ' Depot', 'Available'
FROM generate_series(1, 200) AS g(n)
JOIN cities c ON c.city_no = ((g.n - 1) / 10) + 1
JOIN vehicle_specs s ON s.spec_no = ((g.n - 1) % 12) + 1
JOIN vehicle_categories cat ON cat.name = s.category
ON CONFLICT (registration_number) DO NOTHING;
