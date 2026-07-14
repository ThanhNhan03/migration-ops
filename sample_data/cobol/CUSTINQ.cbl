       IDENTIFICATION DIVISION.
       PROGRAM-ID. CUSTINQ.
      *****************************************************
      * Customer Inquiry - looks up a customer by ID and
      * applies VIP discount rules before returning balance
      *****************************************************
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT CUSTOMER-FILE ASSIGN TO "CUSTMAST"
               ORGANIZATION IS INDEXED
               ACCESS MODE IS RANDOM
               RECORD KEY IS CUST-ID.

       DATA DIVISION.
       FILE SECTION.
       FD  CUSTOMER-FILE.
       COPY CUSTREC.

       WORKING-STORAGE SECTION.
       01  WS-EOF-FLAG             PIC X VALUE 'N'.
       01  WS-VALID-FLAG           PIC X VALUE 'N'.
       01  WS-RETURN-CODE          PIC 9(2) VALUE ZERO.

       PROCEDURE DIVISION.
       0000-MAIN-PARA.
           PERFORM 1000-INIT-PARA
           PERFORM 2000-LOOKUP-CUSTOMER
           IF WS-EOF-FLAG = 'N'
               PERFORM 3000-CALC-BALANCE
           END-IF
           PERFORM 9000-TERMINATE-PARA
           STOP RUN.

       1000-INIT-PARA.
           OPEN INPUT CUSTOMER-FILE.

       2000-LOOKUP-CUSTOMER.
           READ CUSTOMER-FILE
               INVALID KEY MOVE 'Y' TO WS-EOF-FLAG
           END-READ.
           IF WS-EOF-FLAG = 'N'
               CALL 'CUSTVAL' USING CUST-ID WS-VALID-FLAG
               IF WS-VALID-FLAG NOT = 'Y'
                   MOVE 'Y' TO WS-EOF-FLAG
               END-IF
           END-IF.

       3000-CALC-BALANCE.
           PERFORM 3100-APPLY-VIP-DISCOUNT.

       3100-APPLY-VIP-DISCOUNT.
           IF CUST-IS-VIP
               COMPUTE CUST-BALANCE = CUST-BALANCE * 0.95
           END-IF.

       9000-TERMINATE-PARA.
           CLOSE CUSTOMER-FILE.
