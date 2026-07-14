      *****************************************************
      * CUSTREC.CPY - Customer master record layout
      *****************************************************
       01  CUST-RECORD.
           05  CUST-ID                 PIC X(6).
           05  CUST-NAME               PIC X(30).
           05  CUST-BALANCE            PIC S9(7)V99 COMP-3.
           05  CUST-VIP-FLAG           PIC X(1).
               88  CUST-IS-VIP         VALUE 'Y'.
               88  CUST-IS-NOT-VIP     VALUE 'N'.
           05  CUST-LAST-ORDER-DATE    PIC 9(8).
           05  CUST-REGION-CODE REDEFINES CUST-LAST-ORDER-DATE PIC X(8).
           05  CUST-CREDIT-LIMIT       PIC S9(5)V99 COMP-3.
