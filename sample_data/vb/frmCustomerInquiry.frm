VERSION 4.00
Begin VB.Form frmCustomerInquiry
   Caption         =   "Customer Inquiry"
   ClientHeight    =   3195
   ClientLeft      =   1095
   ClientTop       =   1560
   ClientWidth     =   4680
   Begin VB.CommandButton cmdExit
      Caption         =   "Exit"
      Height          =   375
      Left            =   3600
      TabIndex        =   5
      Top             =   2400
      Width           =   1215
   End
   Begin VB.CommandButton cmdSearch
      Caption         =   "Search"
      Height          =   375
      Left            =   2280
      TabIndex        =   4
      Top             =   2400
      Width           =   1215
   End
   Begin VB.TextBox txtBalance
      Height          =   285
      Left            =   2280
      TabIndex        =   3
      Top             =   1800
      Width           =   1815
   End
   Begin VB.TextBox txtName
      Height          =   285
      Left            =   2280
      TabIndex        =   2
      Top             =   1200
      Width           =   2415
   End
   Begin VB.TextBox txtCustID
      Height          =   285
      Left            =   2280
      TabIndex        =   1
      Top             =   600
      Width           =   1215
   End
   Begin VB.Label lblStatus
      Caption         =   ""
      Height          =   255
      Left            =   240
      TabIndex        =   6
      Top             =   2880
      Width           =   4215
   End
   Begin VB.Label Label3
      Caption         =   "Balance:"
      Height          =   255
      Left            =   240
      TabIndex        =   0
      Top             =   1800
      Width           =   1815
   End
   Begin VB.Label Label2
      Caption         =   "Name:"
      Height          =   255
      Left            =   240
      Top             =   1200
      Width           =   1815
   End
   Begin VB.Label Label1
      Caption         =   "Customer ID:"
      Height          =   255
      Left            =   240
      Top             =   600
      Width           =   1815
   End
End
Attribute VB_Name = "frmCustomerInquiry"
Attribute VB_Creatable = False
Attribute VB_Exposed = False
Option Explicit

Private Sub Form_Load()
    txtCustID.Text = ""
    txtName.Text = ""
    txtBalance.Text = ""
    lblStatus.Caption = ""
End Sub

Private Sub cmdSearch_Click()
    Dim custId As String
    Dim resultName As String
    Dim resultBalance As String
    Dim vipFlag As String
    Dim rc As Integer

    custId = txtCustID.Text

    ' Calls the COBOL CUSTINQ program through the legacy interop wrapper
    rc = CallCobolCUSTINQ(custId, resultName, resultBalance, vipFlag)

    If rc = 0 Then
        txtName.Text = resultName
        txtBalance.Text = resultBalance
        lblStatus.Caption = "Customer found."
    Else
        txtName.Text = ""
        txtBalance.Text = ""
        lblStatus.Caption = "Customer not found."
    End If
End Sub

Private Sub cmdExit_Click()
    Unload Me
End Sub
