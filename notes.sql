-- create database
create database Clockedin;

-- use our database
use Clockedin;

-- Employee entity
create table Employee (
	e_id int primary key,
	first_name varchar(50),
	last_name varchar(50),
	role varchar(50),
	daily_hours int,
	password varchar(255), -- for hashing

	manager_id int,
	foreign key (manager_id) references Employee(e_id)
);

--  Attendance entity
create table Attendance (
	check_in_time time,
	check_out_time time,
	att_date date,

	e_id int,
	primary key (e_id, att_date),
	foreign key (e_id) references Employee(e_id) on delete cascade
);

-- Leave_request entity
create table Leave_request (
	request_id int primary key,
	request_date date,
	reason varchar(1000),
	status varchar(20) default 'Pending',
	leave_start_date date,
	leave_end_date date,

	e_id int,
	foreign key (e_id) references Employee(e_id) on delete cascade,

	l_id int,
	foreign key(l_id) references Leave_type(l_id)
);

-- Leave_type entity
create table Leave_type (
	l_id int primary key,
	l_name varchar(50),
	l_length int,

	-- criticality must be between 1 and 5
	criticality int check (criticality between 1 and 5)
);

-- sysadmin entity
create table sysadmin (
    s_id int primary key,
    name varchar(50),
    password varchar(255) -- for hashing
);

-- adding sample data to each table

-- Leave_type sample data (Leave_type is a static table its data is never changed only used)
INSERT INTO Leave_type (l_id, l_name, l_length, criticality)
VALUES 
    (1, 'Casual Leave', 3, 1),
    (2, 'Annual Vacation', 21, 2),
    (3, 'Sick Leave', 14, 4),
    (4, 'Emergency Leave', 5, 5),
    (5, 'Maternity / Paternity Leave', 90, 4),
    (6, 'Bereavement Leave', 5, 5);

-- Employee sample data
INSERT INTO Employee (e_id, first_name, last_name, role, daily_hours, password, manager_id)
VALUES
    -- manager role
    (1, 'Tariq', 'Mansour', 'manager', 8, 'scrypt:32768:8:1$U41tsvP925xMiunL$776a10c0d0623c53644c1dc05c79a51b257487a6e9f54122a23f85102e750f0433986c70fd9a634f1571da1114ac375773344f9868635a012929369b29deb8ec', NULL),

    -- hr_officer role
    (2, 'Nadia', 'Hassan', 'hr_officer', 8, 'scrypt:32768:8:1$U41tsvP925xMiunL$776a10c0d0623c53644c1dc05c79a51b257487a6e9f54122a23f85102e750f0433986c70fd9a634f1571da1114ac375773344f9868635a012929369b29deb8ec', 1),

    -- normal employees
    (3, 'Omar', 'Khaled', 'employee', 8, 'scrypt:32768:8:1$U41tsvP925xMiunL$776a10c0d0623c53644c1dc05c79a51b257487a6e9f54122a23f85102e750f0433986c70fd9a634f1571da1114ac375773344f9868635a012929369b29deb8ec', 1),
    (4, 'Salma', 'Adel', 'employee', 6, 'scrypt:32768:8:1$U41tsvP925xMiunL$776a10c0d0623c53644c1dc05c79a51b257487a6e9f54122a23f85102e750f0433986c70fd9a634f1571da1114ac375773344f9868635a012929369b29deb8ec', 1),
    (5, 'Youssef', 'Samir', 'employee', 8, 'scrypt:32768:8:1$U41tsvP925xMiunL$776a10c0d0623c53644c1dc05c79a51b257487a6e9f54122a23f85102e750f0433986c70fd9a634f1571da1114ac375773344f9868635a012929369b29deb8ec', 1);

-- Attendance sample data
INSERT INTO Attendance (e_id, att_date, check_in_time, check_out_time)
VALUES
    -- Omar (e_id = 3) clocked in & out across two different days
    (3, '2026-12-01', '09:00:00', '17:05:00'),
    (3, '2026-12-02', '09:15:00', '16:30:00'), -- Left early (under 8 hours)

    -- Nadia (HR Officer, e_id = 2)
    (2, '2026-12-01', '08:55:00', '17:00:00'),

    -- Salma (e_id = 4, 6-hour daily shift)
    (4, '2026-12-01', '10:00:00', '16:00:00'),

    -- Youssef (e_id = 5) clocked in today, hasn't clocked out yet
    (5, '2026-12-05', '09:02:00', NULL);

-- Leave_request sample data
INSERT INTO Leave_request (req_id, e_id, l_id, start_date, end_date, reason, status)
VALUES
    -- Pending request for Tariq (Manager) to review
    (1, 3, 2, '2026-12-20', '2026-12-24', 'Family trip for winter break', 'Pending'),

    -- Already approved sick leave
    (2, 4, 3, '2026-11-18', '2026-11-19', 'Had a high fever and flu', 'Approved'),

    -- Denied emergency request
    (3, 5, 4, '2026-12-10', '2026-12-12', 'Personal errands', 'Denied');

-- sysadmin sample data
INSERT INTO Sysadmin (admin_id, username, password)
VALUES
    (1, 'admin', 'scrypt:32768:8:1$U41tsvP925xMiunL$776a10c0d0623c53644c1dc05c79a51b257487a6e9f54122a23f85102e750f0433986c70fd9a634f1571da1114ac375773344f9868635a012929369b29deb8ec');
