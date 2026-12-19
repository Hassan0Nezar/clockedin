-- run this once in ssms (it is safe to run again)
-- run email_update.sql first if you haven't yet
use Clockedin;
go

-- leave requests: who reviewed it, when, and the manager's note
if col_length('Leave_request', 'reviewed_by') is null
    alter table Leave_request add reviewed_by int null, reviewed_at datetime null, manager_note varchar(500) null;
go

-- leave types: days allowed per year (l_length stays as the max for one request)
if col_length('Leave_type', 'days_per_year') is null
    alter table Leave_type add days_per_year int null;
go

update Leave_type
set days_per_year = case l_id
    when 1 then 6
    when 2 then 21
    when 3 then 14
    when 4 then 5
    when 5 then 90
    when 6 then 5
    else l_length
end
where days_per_year is null;
go

-- messages shown to an employee (bell in the navbar)
if object_id('Notification', 'U') is null
create table Notification (
    n_id int identity(1, 1) primary key,
    e_id int not null,
    message varchar(300) not null,
    created_at datetime not null default getdate(),
    is_read bit not null default 0,
    foreign key (e_id) references Employee(e_id) on delete cascade
);
go

-- who did what (no foreign key so the log survives deleted employees)
if object_id('Audit_log', 'U') is null
create table Audit_log (
    log_id int identity(1, 1) primary key,
    actor_id int null,
    actor_name varchar(100) null,
    action varchar(50) not null,
    details varchar(300) null,
    created_at datetime not null default getdate()
);
go

-- "i forgot to clock out" requests, approved by the manager
if object_id('Correction_request', 'U') is null
create table Correction_request (
    c_id int identity(1, 1) primary key,
    e_id int not null,
    att_date date not null,
    new_check_out time not null,
    reason varchar(300) not null,
    status varchar(20) not null default 'Pending',
    decided_by int null,
    request_date date not null default getdate(),
    foreign key (e_id) references Employee(e_id) on delete cascade
);
go
