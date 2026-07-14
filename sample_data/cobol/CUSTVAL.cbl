       IDENTIFICATION DIVISION.
       PROGRAM-ID. CUSTVAL.
      *****************************************************
      * Customer Validation - checks a customer ID against
      * simple business rules. Called by CUSTINQ.
      *****************************************************
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-ID-LENGTH            PIC 9(2).

       LINKAGE SECTION.
       01  LK-CUST-ID              PIC X(6).
       01  LK-VALID-FLAG           PIC X(1).

       PROCEDURE DIVISION USING LK-CUST-ID LK-VALID-FLAG.
       0000-MAIN-PARA.
           PERFORM 1000-CHECK-FORMAT
           GOBACK.

       1000-CHECK-FORMAT.
           IF LK-CUST-ID = SPACES OR LK-CUST-ID = LOW-VALUES
               MOVE 'N' TO LK-VALID-FLAG
           ELSE
               MOVE 'Y' TO LK-VALID-FLAG
           END-IF.
