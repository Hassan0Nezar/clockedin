USE Clockedin;
GO

-- adds an admin with id 999 so it never clashes with an employee id
-- the password is copied from employee 1, so it is pass123 on the sample data
IF NOT EXISTS (SELECT 1 FROM sysadmin WHERE s_id = 999)
BEGIN
    -- if s_id is an identity column, sql server needs this switch to accept 999
    IF COLUMNPROPERTY(OBJECT_ID('sysadmin'), 's_id', 'IsIdentity') = 1
    BEGIN
        SET IDENTITY_INSERT sysadmin ON;
        INSERT INTO sysadmin (s_id, name, password)
        SELECT 999, 'Admin', password FROM Employee WHERE e_id = 1;
        SET IDENTITY_INSERT sysadmin OFF;
    END
    ELSE
    BEGIN
        INSERT INTO sysadmin (s_id, name, password)
        SELECT 999, 'Admin', password FROM Employee WHERE e_id = 1;
    END
END
GO

SELECT s_id, name FROM sysadmin;
