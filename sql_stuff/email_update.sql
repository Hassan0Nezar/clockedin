-- run this in ssms on the Clockedin database
use Clockedin;
go

-- new email column (stays empty for existing employees)
alter table Employee add email varchar(100) null;
go

-- new test employee with a real email, takes the next free id
insert into Employee (e_id, first_name, last_name, role, daily_hours, password, manager_id, email)
select isnull(max(e_id), 0) + 1, 'Hassan', 'Nezar', 'employee', 8,
    'scrypt:32768:8:1$U41tsvP925xMiunL$776a10c0d0623c53644c1dc05c79a51b257487a6e9f54122a23f85102e750f0433986c70fd9a634f1571da1114ac375773344f9868635a012929369b29deb8ec',
    1, 's-hassan.hemida@zewailcity.edu.eg'
from Employee;
go
