"""
Tally Client Module

Main client class for interacting with Tally Prime XML API.
Contains a comprehensive suite of methods for managing companies,
ledgers, stock items, groups, vouchers, and financial reports.
"""

import requests
import xml.etree.ElementTree as ET
import logging
from datetime import datetime
from typing import Optional, List, Dict, Union, Any

from .exceptions import (
    TallyError, 
    TallyConnectionError, 
    TallyAPIError, 
    TallyValidationError,
    TallyXMLError
)

# Configure logging
logger = logging.getLogger(__name__)


class TallyClient:
    """
    A comprehensive client for interacting with TallyPrime and Tally.ERP 9 through XML API.
    
    Exposes over 35+ methods covering:
    - Connection & Administration
    - Master Data Management (CRUD for Ledgers, Companies, Stock Items, Groups, Units)
    - Transaction Processing (Receipt, Journal, Alter, Cancel Vouchers)
    - Financial & Inventory Reporting (Sales Registers, Bill Receivables, Payslips, Stock Ageing)
    
    Args:
        tally_url (str): Tally server URL (default: "http://localhost")
        tally_port (int): Tally server port (default: 9000)
        timeout (int): Request timeout in seconds (default: 30)
    """
    
    def __init__(self, tally_url: str = "http://localhost", tally_port: int = 9000, timeout: int = 30):
        """Initialize TallyClient with server URL and port."""
        self.tally_url = tally_url
        self.tally_port = tally_port
        self.timeout = timeout
        self.endpoint = f"{tally_url}:{tally_port}"
        
    def _send_request(self, xml_request: str) -> str:
        """
        Send XML request to Tally server with proper error handling.
        
        Args:
            xml_request (str): XML request string
            
        Returns:
            str: XML response from Tally
            
        Raises:
            TallyConnectionError: If connection to Tally fails
            TallyAPIError: If Tally returns an error response
        """
        try:
            response = requests.post(
                self.endpoint, 
                data=xml_request,
                timeout=self.timeout,
                headers={'Content-Type': 'application/x-www-form-urlencoded'}
            )
            
            if response.status_code == 200:
                # Check for Tally-specific errors in the response
                if "LINEERROR" in response.text or "ERRORMSG" in response.text:
                    raise TallyAPIError(
                        f"Tally API returned an error: {response.text[:500]}...",
                        status_code=response.status_code,
                        response_text=response.text
                    )
                return response.text
            else:
                raise TallyAPIError(
                    f"HTTP {response.status_code}: {response.text[:200]}...",
                    status_code=response.status_code,
                    response_text=response.text
                )
                
        except requests.exceptions.Timeout:
            raise TallyConnectionError(f"Request timed out after {self.timeout} seconds")
        except requests.exceptions.ConnectionError:
            raise TallyConnectionError(f"Could not connect to Tally at {self.endpoint}")
        except requests.exceptions.RequestException as e:
            raise TallyConnectionError(f"Request failed: {str(e)}")
    
    def test_connection(self) -> bool:
        """
        Test connection to Tally server.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            response = requests.post(
                self.endpoint, 
                data="",
                timeout=5,
                headers={'Content-Type': 'application/x-www-form-urlencoded'}
            )
            return response.status_code == 200
        except Exception:
            return False
            
    def get_current_company(self) -> str:
        """
        Get current company name from Tally.
        
        Returns:
            str: XML response with current company information
        """
        xml_request = """<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CompanyInfo</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES />
            <TDL>
                <TDLMESSAGE>
                    <OBJECT NAME="CurrentCompany">
                        <LOCALFORMULA>CurrentCompany:##SVCURRENTCOMPANY</LOCALFORMULA>
                    </OBJECT>
                    <COLLECTION NAME="CompanyInfo">
                        <OBJECTS>CurrentCompany</OBJECTS>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        
        return self._send_request(xml_request)
    
    # -------------------- Collections --------------------
    
    def get_companies_list(self, include_simple_companies: bool = False) -> str:
        """
        Get list of companies from Tally.
        
        Args:
            include_simple_companies (bool): Include simple companies in the list
            
        Returns:
            str: XML response with company list
        """
        simple_companies_value = "Yes" if include_simple_companies else "No"
        
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>List of Companies</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
            <SVIsSimpleCompany>{simple_companies_value}</SVIsSimpleCompany>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION ISMODIFY="No" ISFIXED="No" ISINITIALIZE="Yes" ISOPTION="No" ISINTERNAL="No" NAME="List of Companies">
                        <TYPE>Company</TYPE>
                        <NATIVEMETHOD>Name</NATIVEMETHOD>
                    </COLLECTION>
                    <ExportHeader>EmpId:5989</ExportHeader>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        
        return self._send_request(xml_request)
    
    def get_ledgers_list(self, company_name: Optional[str] = None) -> str:
        """
        Get list of ledgers from Tally.
        
        Args:
            company_name (str, optional): Company name. If None, uses the current company.
            
        Returns:
            str: XML response with ledgers list
        """
        company_element = f"<SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>" if company_name else ""
        
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>Ledgers</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
                {company_element}
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION ISMODIFY="No" ISFIXED="No" ISINITIALIZE="No" ISOPTION="No" ISINTERNAL="No" NAME="Ledgers">
                        <TYPE>Ledger</TYPE>
                        <NATIVEMETHOD>Address</NATIVEMETHOD>
                        <NATIVEMETHOD>Masterid</NATIVEMETHOD>
                        <NATIVEMETHOD>*</NATIVEMETHOD>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        
        return self._send_request(xml_request)

    def get_stock_items_list(self) -> str:
        """
        Get list of stock items from Tally.
        
        Returns:
            str: XML response with stock items list
        """
        xml_request = """<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>Custom List of StockItems</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES />
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION ISMODIFY="No" ISFIXED="No" ISINITIALIZE="Yes" ISOPTION="No" ISINTERNAL="No" NAME="Custom List of StockItems">
                        <TYPE>StockItem</TYPE>
                        <NATIVEMETHOD>MasterID</NATIVEMETHOD>
                        <NATIVEMETHOD>GUID</NATIVEMETHOD>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def get_vouchers_by_type(self, company_name: str, from_date: str, to_date: str, voucher_type: str = "Attendance") -> str:
        """
        Get vouchers filtered by type and date range.
        
        Args:
            company_name (str): Company name
            from_date (str): From date (format: DD-MMM-YYYY or YYYYMMDD)
            to_date (str): To date (format: DD-MMM-YYYY or YYYYMMDD)
            voucher_type (str): Specific Voucher Type Name (default: 'Attendance')
            
        Returns:
            str: XML response with vouchers
        """
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export</TALLYREQUEST>
        <TYPE>Data</TYPE>
        <ID>List Of Vouchers</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
                <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                <SVFROMDATE TYPE="Date">{from_date}</SVFROMDATE>
                <SVTODATE TYPE="Date">{to_date}</SVTODATE>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <REPORT ISMODIFY="No" ISFIXED="No" ISINITIALIZE="No" ISOPTION="No" ISINTERNAL="No" NAME="List Of Vouchers">
                        <FORMS>List Of Vouchers</FORMS>
                    </REPORT>
                    <FORM ISMODIFY="No" ISFIXED="No" ISINITIALIZE="No" ISOPTION="No" ISINTERNAL="No" NAME="List Of Vouchers">
                        <TOPPARTS>List Of Vouchers</TOPPARTS>
                        <XMLTAG>ListOfVouchers</XMLTAG>
                    </FORM>
                    <PART ISMODIFY="No" ISFIXED="No" ISINITIALIZE="No" ISOPTION="No" ISINTERNAL="No" NAME="List Of Vouchers">
                        <TOPLINES>List Of Vouchers</TOPLINES>
                        <REPEAT>List Of Vouchers : FormList Of Vouchers</REPEAT>
                        <SCROLLED>Vertical</SCROLLED>
                    </PART>
                    <LINE ISMODIFY="No" ISFIXED="No" ISINITIALIZE="No" ISOPTION="No" ISINTERNAL="No" NAME="List Of Vouchers">
                        <LEFTFIELDS>MASTERID</LEFTFIELDS>
                        <LEFTFIELDS>VoucherNumber</LEFTFIELDS>
                        <LEFTFIELDS>Date</LEFTFIELDS>
                    </LINE>
                    <FIELD ISMODIFY="No" ISFIXED="No" ISINITIALIZE="No" ISOPTION="No" ISINTERNAL="No" NAME="MASTERID">
                        <SET>$MASTERID</SET>
                        <XMLTAG>MASTERID</XMLTAG>
                    </FIELD>
                    <FIELD ISMODIFY="No" ISFIXED="No" ISINITIALIZE="No" ISOPTION="No" ISINTERNAL="No" NAME="VoucherNumber">
                        <SET>$VoucherNumber</SET>
                        <XMLTAG>VoucherNumber</XMLTAG>
                    </FIELD>
                    <FIELD ISMODIFY="No" ISFIXED="No" ISINITIALIZE="No" ISOPTION="No" ISINTERNAL="No" NAME="Date">
                        <SET>$Date</SET>
                        <XMLTAG>Date</XMLTAG>
                    </FIELD>
                    <COLLECTION ISMODIFY="No" ISFIXED="No" ISINITIALIZE="No" ISOPTION="No" ISINTERNAL="No" NAME="FormList Of Vouchers">
                        <TYPE>Voucher</TYPE>
                        <FILTERS>VoucherType</FILTERS>
                    </COLLECTION>
                    <SYSTEM TYPE="Formulae" NAME="VoucherType">$VoucherTypeName = "{voucher_type}"</SYSTEM>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def get_groups_list(self, company_name: Optional[str] = None) -> str:
        """
        Get list of accounts groups from Tally.
        
        Args:
            company_name (str, optional): Company name. If None, uses the current company.
            
        Returns:
            str: XML response with groups list
        """
        company_element = f"<SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>" if company_name else ""
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>List of Groups</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
                {company_element}
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="List of Groups" ISMODIFY="No" ISFIXED="No" ISINITIALIZE="No" ISOPTION="No" ISINTERNAL="No">
                        <TYPE>Group</TYPE>
                        <FETCH>Name, Parent, MasterID</FETCH>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    # -------------------- Reports & Financials --------------------

    def get_sales_report(self) -> str:
        """
        Fetches all Sales Vouchers for Current Period.
        
        Returns:
            str: XML response with sales vouchers
        """
        xml_request = """<ENVELOPE>
<HEADER>
<VERSION>1</VERSION>
<TALLYREQUEST>EXPORT</TALLYREQUEST>
<TYPE>COLLECTION</TYPE>
<ID>Sales Vouchers</ID>
</HEADER>
<BODY>
<DESC>
<STATICVARIABLES>
<SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
</STATICVARIABLES>
<TDL>
<TDLMESSAGE>
</TDLMESSAGE>
</TDL>
</DESC>
</BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def get_payslip(self, from_date: str, to_date: str, employee_name: str) -> bytes:
        """
        Get employee payslip as raw PDF bytes.
        
        Args:
            from_date (str): From date (format: YYYYMMDD)
            to_date (str): To date (format: YYYYMMDD)
            employee_name (str): Employee name (Cost Centre Name)
            
        Returns:
            bytes: Raw binary content of the PDF payslip
            
        Raises:
            TallyAPIError: If the remote request fails
        """
        xml_request = f"""<ENVELOPE>
<HEADER>
<TALLYREQUEST>Export Data</TALLYREQUEST>
</HEADER>
<BODY>
<EXPORTDATA>
<REQUESTDESC>
<REPORTNAME>SelectiveEmployeePaySlip</REPORTNAME>
<STATICVARIABLES>
<SVEXPORTFORMAT>$$SysName:pdf</SVEXPORTFORMAT>
<SVFROMDATE>{from_date}</SVFROMDATE>
<SVTODATE>{to_date}</SVTODATE>
<CostCentreName>{employee_name}</CostCentreName>
</STATICVARIABLES>
</REQUESTDESC>
</EXPORTDATA>
</BODY>
</ENVELOPE>"""
        try:
            response = requests.post(self.endpoint, data=xml_request, timeout=self.timeout)
            if response.status_code == 200:
                return response.content
            else:
                raise TallyAPIError(
                    f"HTTP {response.status_code} fetching payslip: {response.text[:200]}...",
                    status_code=response.status_code,
                    response_text=response.text
                )
        except requests.exceptions.RequestException as e:
            raise TallyConnectionError(f"Failed to fetch payslip: {str(e)}")

    def get_sales_report_voucher_register(self, from_date: str, to_date: str, company_name: str, voucher_type: str = "Sales") -> str:
        """
        Get sales report using the Voucher Register.
        
        Args:
            from_date (str): From date (format: YYYYMMDD)
            to_date (str): To date (format: YYYYMMDD)
            company_name (str): Company name
            voucher_type (str): Voucher type (default: 'Sales')
            
        Returns:
            str: XML response with sales report
        """
        xml_request = f"""<ENVELOPE>
  <HEADER>
    <VERSION>1</VERSION>
    <TALLYREQUEST>EXPORT</TALLYREQUEST>
    <TYPE>DATA</TYPE>
    <ID>Voucher Register</ID>
  </HEADER>
  <BODY>
    <DESC>
      <STATICVARIABLES>
        <SVEXPORTFORMAT>$$SysName:xml</SVEXPORTFORMAT>
        <SVFROMDATE TYPE="DATE">{from_date}</SVFROMDATE>
        <SVTODATE TYPE="DATE">{to_date}</SVTODATE>
        <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
        <VOUCHERTYPENAME TYPE="STRING">{voucher_type}</VOUCHERTYPENAME>
      </STATICVARIABLES>
    </DESC>
  </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def get_bill_receivables(self, from_date: str, to_date: str, company_name: str) -> str:
        """
        Get bill receivables report.
        
        Args:
            from_date (str): From date (format: DD-MMM-YYYY)
            to_date (str): To date (format: DD-MMM-YYYY)
            company_name (str): Company name
            
        Returns:
            str: XML response with bill receivables
        """
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <EXPORTDATA>
            <REQUESTDESC>
                <STATICVARIABLES>
                    <SVViewName>Accounting Voucher View</SVViewName>
                    <SVFROMDATE>{from_date}</SVFROMDATE>
                    <SVTODATE>{to_date}</SVTODATE>
                    <SVEXPORTFORMAT>$$SysName:xml</SVEXPORTFORMAT>
                    <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                </STATICVARIABLES>
                <REPORTNAME>Bills Receivable</REPORTNAME>
            </REQUESTDESC>
        </EXPORTDATA>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def get_ledger_vouchers(self, from_date: str, to_date: str, ledger_name: str = "Sales") -> str:
        """
        Get vouchers for a specific ledger.
        
        Args:
            from_date (str): From date (format: DD-MMM-YYYY or YYYYMMDD)
            to_date (str): To date (format: DD-MMM-YYYY or YYYYMMDD)
            ledger_name (str): Ledger name (default: 'Sales')
            
        Returns:
            str: XML response with ledger vouchers
        """
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>Vouchers</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
                <SVViewName>Accounting Voucher View</SVViewName>
                <SVFROMDATE>{from_date}</SVFROMDATE>
                <SVTODATE TYPE="Date">{to_date}</SVTODATE>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION ISMODIFY="No" ISFIXED="No" ISINITIALIZE="No" ISOPTION="No" ISINTERNAL="No" NAME="Vouchers">
                        <TYPE> Vouchers</TYPE>
                        <Childof>{ledger_name}</Childof>
                        <NATIVEMETHOD>*</NATIVEMETHOD>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def get_group_vouchers(self, from_date: str, to_date: str, group_name: str = "Sales Accounts") -> str:
        """
        Get vouchers for a specific group of accounts.
        
        Args:
            from_date (str): From date (format: DD-MMM-YYYY or YYYYMMDD)
            to_date (str): To date (format: DD-MMM-YYYY or YYYYMMDD)
            group_name (str): Group name (default: 'Sales Accounts')
            
        Returns:
            str: XML response with group vouchers
        """
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>Vouchers</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
                <SVViewName>Accounting Voucher View</SVViewName>
                <SVFROMDATE>{from_date}</SVFROMDATE>
                <SVTODATE TYPE="Date">{to_date}</SVTODATE>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION ISMODIFY="No" ISFIXED="No" ISINITIALIZE="No" ISOPTION="No" ISINTERNAL="No" NAME="Vouchers">
                        <TYPE> Vouchers : Group</TYPE>
                        <Childof>{group_name}</Childof>
                        <NATIVEMETHOD>*</NATIVEMETHOD>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def get_stock_vouchers_summary(self, stock_item_name: str, explode_vnum: bool = True, explode_flag: bool = False) -> str:
        """
        Get stock vouchers summary report.
        
        Args:
            stock_item_name (str): Stock item name
            explode_vnum (bool): Include voucher numbers if True
            explode_flag (bool): Include detailed format if True
            
        Returns:
            str: XML response with stock vouchers summary
        """
        explode_vnum_value = "Yes" if explode_vnum else "No"
        explode_flag_value = "Yes" if explode_flag else "No"
        
        xml_request = f"""<ENVELOPE>
<HEADER>
<VERSION>1</VERSION>
<TALLYREQUEST>Export</TALLYREQUEST>
<TYPE>Data</TYPE>
<ID>Stock Vouchers</ID>
</HEADER>
<BODY>
<DESC>
<STATICVARIABLES>
<SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
<ExplodeVNum>{explode_vnum_value}</ExplodeVNum>
<EXPLODEFLAG>{explode_flag_value}</EXPLODEFLAG>
<StockItemName>{stock_item_name}</StockItemName>
</STATICVARIABLES>
</DESC>
</BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def get_stock_ageing(self, stock_group_name: str, from_date: str, to_date: str) -> str:
        """
        Get stock ageing report.
        
        Args:
            stock_group_name (str): Stock group name
            from_date (str): From date (format: DD-MMM-YYYY)
            to_date (str): To date (format: DD-MMM-YYYY)
            
        Returns:
            str: XML response with stock ageing report
        """
        xml_request = f"""<ENVELOPE>
<HEADER>
<VERSION>1</VERSION>
<TALLYREQUEST>Export</TALLYREQUEST>
<TYPE>Data</TYPE>
<ID>StockAgeing</ID>
</HEADER>
<BODY>
<DESC>
<STATICVARIABLES>
<SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
<StockGroupName>{stock_group_name}</StockGroupName>
<StockAgeFrom>{from_date}</StockAgeFrom> <StockAgeTo>{to_date}</StockAgeTo> 
</STATICVARIABLES>
</DESC>
</BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def get_list_of_accounts(self, from_date: str = "", to_date: str = "") -> str:
        """
        Get list of accounts.
        
        Args:
            from_date (str): From date (format: YYMMDD)
            to_date (str): To date (format: YYMMDD)
            
        Returns:
            str: XML response with list of accounts
        """
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Export data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <EXPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>List of Accounts</REPORTNAME>
                <STATICVARIABLES>
                    <SVFROMDATE>{from_date}</SVFROMDATE>
                    <SVTODATE>{to_date}</SVTODATE>
                    <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
                </STATICVARIABLES>
            </REQUESTDESC>
        </EXPORTDATA>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    # -------------------- Entity Queries --------------------

    def get_ledger_by_name(self, ledger_name: str, from_date: Optional[str] = None, to_date: Optional[str] = None) -> str:
        """
        Get details of a specific ledger by name.
        
        Args:
            ledger_name (str): Ledger name
            from_date (str, optional): From date (format: YYYYMMDD)
            to_date (str, optional): To date (format: YYYYMMDD)
            
        Returns:
            str: XML response with ledger details
        """
        date_vars = ""
        if from_date and to_date:
            date_vars = f"""<SVFROMDATE TYPE="Date">{from_date}</SVFROMDATE>
                <SVTODATE TYPE="Date">{to_date}</SVTODATE>"""
        
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>Ledgers</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
                {date_vars}
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION ISMODIFY="No" ISFIXED="No" ISINITIALIZE="No" ISOPTION="No" ISINTERNAL="No" NAME="Ledgers">
                        <TYPE>Ledger</TYPE>
                        <NATIVEMETHOD>Address</NATIVEMETHOD>
                        <NATIVEMETHOD>*</NATIVEMETHOD>
                        <FILTERS>Ledgerfilter</FILTERS>
                    </COLLECTION>
                    <SYSTEM TYPE="Formulae" NAME="Ledgerfilter">$Name="{ledger_name}"</SYSTEM>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def get_voucher_by_master_id(self, master_id: str, company_name: Optional[str] = None) -> str:
        """
        Get details of a specific voucher by its internal Tally Master ID.
        
        Args:
            master_id (str): Master ID of the voucher
            company_name (str, optional): Company name
            
        Returns:
            str: XML response with voucher details
        """
        company_element = f"<SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>" if company_name else ""
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>EXPORT</TALLYREQUEST>
        <TYPE>Object</TYPE>
        <SUBTYPE>VOUCHER</SUBTYPE>
        <ID TYPE="Name">ID:'{master_id}'</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
            {company_element}
                <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
                <SVViewName>Accounting Voucher View</SVViewName>
            </STATICVARIABLES>
            <FETCHLIST>
                <FETCH>*</FETCH>
            </FETCHLIST>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def get_voucher_by_number_and_date(self, voucher_date: str, voucher_number: str, company_name: Optional[str] = None) -> str:
        """
        Get details of a voucher by its number and date.
        
        Args:
            voucher_date (str): Voucher date (format: DD-MMM-YYYY)
            voucher_number (str): Voucher number
            company_name (str, optional): Company name
            
        Returns:
            str: XML response with voucher details
        """
        company_element = f"<SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>" if company_name else ""
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>EXPORT</TALLYREQUEST>
        <TYPE>Object</TYPE>
        <SUBTYPE>VOUCHER</SUBTYPE>
        <ID TYPE="Name">Date:'{voucher_date}':VoucherNumber:'{voucher_number}'</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
            {company_element}
                <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
                <SVViewName>Accounting Voucher View</SVViewName>
            </STATICVARIABLES>
            <FETCHLIST>
                <FETCH>*</FETCH>
            </FETCHLIST>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def get_stock_item_by_master_id(self, master_id: str) -> str:
        """
        Get details of a stock item by its Master ID.
        
        Args:
            master_id (str): Master ID of stock item
            
        Returns:
            str: XML response with stock item details
        """
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustColl</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION ISMODIFY="No" ISFIXED="No" ISINITIALIZE="No" ISOPTION="No" ISINTERNAL="No" NAME="CustColl">
                        <TYPE>masters</TYPE>
                        <NATIVEMETHOD>*</NATIVEMETHOD>
                        <FILTERS>filter</FILTERS>
                    </COLLECTION>
                    <SYSTEM TYPE="Formulae" NAME="filter">$Masterid={master_id}</SYSTEM>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    # -------------------- Master CRUD Operations --------------------
    
    def create_ledger(self, name: str, parent: Optional[str] = None, 
                     address: Optional[str] = None, country: Optional[str] = None, 
                     state: Optional[str] = None, mobile: Optional[str] = None, 
                     gstin: Optional[str] = None) -> str:
        """
        Create a new ledger in Tally.
        
        Args:
            name (str): Name of the ledger
            parent (str, optional): Parent ledger/group name
            address (str, optional): Address of the party
            country (str, optional): Country of residence
            state (str, optional): State name
            mobile (str, optional): Mobile number
            gstin (str, optional): GST Identification Number
            
        Returns:
            str: XML response confirming creation
            
        Raises:
            TallyValidationError: If required parameters are missing
        """
        if not name or not name.strip():
            raise TallyValidationError("Ledger name is required")
            
        # Building the optional elements
        parent_element = f"<PARENT>{parent}</PARENT>" if parent else ""
        address_element = f"<ADDRESS>{address}</ADDRESS>" if address else ""
        country_element = f"<COUNTRYOFRESIDENCE>{country}</COUNTRYOFRESIDENCE>" if country else ""
        state_element = f"<LEDSTATENAME>{state}</LEDSTATENAME>" if state else ""
        mobile_element = f"<LEDGERMOBILE>{mobile}</LEDGERMOBILE>" if mobile else ""
        gstin_element = f"<PARTYGSTIN>{gstin}</PARTYGSTIN>" if gstin else ""
        
        xml_request = f"""<ENVELOPE>
        <HEADER>
            <TALLYREQUEST>Import Data</TALLYREQUEST>
        </HEADER>
        <BODY>
            <IMPORTDATA>
                <REQUESTDESC>
                    <REPORTNAME>All Masters</REPORTNAME>
                </REQUESTDESC>
                <REQUESTDATA>
                    <TALLYMESSAGE xmlns:UDF="TallyUDF">
                        <LEDGER Action="Create">
                            <NAME>{name}</NAME>
                            {parent_element}
                            {address_element}
                            {country_element}
                            {state_element}
                            {mobile_element}
                            {gstin_element}
                        </LEDGER>
                    </TALLYMESSAGE>
                </REQUESTDATA>
            </IMPORTDATA>
        </BODY>
    </ENVELOPE>"""
        
        return self._send_request(xml_request)
    
    def create_company(self, company_name: str, mailing_name: Optional[str] = None, 
                      address_list: Optional[List[str]] = None, state: Optional[str] = None,
                      pincode: Optional[str] = None, country: Optional[str] = None, 
                      email: Optional[str] = None, financial_year_from: str = "20250401",
                      books_from: str = "20250401", base_currency_symbol: str = "₹", 
                      base_currency_formal_name: str = "Indian Rupees", 
                      enable_bill_wise: bool = True, enable_cost_centers: bool = False, 
                      enable_inventory: bool = True) -> str:
        """
        Create a new company in Tally.
        
        Args:
            company_name (str): Name of the company
            mailing_name (str, optional): Mailing name of the company
            address_list (List[str], optional): List of address lines
            state (str, optional): State name
            pincode (str, optional): Pincode
            country (str, optional): Country name
            email (str, optional): Email address
            financial_year_from (str): Financial year from date (format: YYYYMMDD)
            books_from (str): Books from date (format: YYYYMMDD)
            base_currency_symbol (str): Base currency symbol
            base_currency_formal_name (str): Base currency formal name
            enable_bill_wise (bool): Enable bill-wise details
            enable_cost_centers (bool): Enable cost centers
            enable_inventory (bool): Enable inventory
            
        Returns:
            str: XML response confirming creation
            
        Raises:
            TallyValidationError: If required parameters are missing or invalid
        """
        if not company_name or not company_name.strip():
            raise TallyValidationError("Company name is required")
            
        # Set default mailing name if not provided
        if not mailing_name:
            mailing_name = company_name
            
        # Process optional address list
        address_element = ""
        if address_list and isinstance(address_list, list):
            address_lines = ""
            for addr in address_list:
                address_lines += f"<ADDRESS>{addr}</ADDRESS>\n"
            address_element = f"""<ADDRESS.LIST TYPE="String">
                {address_lines}
            </ADDRESS.LIST>"""
            
        # Process other optional elements
        state_element = f"<STATENAME>{state}</STATENAME>" if state else ""
        pincode_element = f"<PINCODE>{pincode}</PINCODE>" if pincode else ""
        country_element = f"<COUNTRYNAME>{country}</COUNTRYNAME>" if country else ""
        email_element = f"<EMAIL>{email}</EMAIL>" if email else ""
        
        # Convert boolean settings to Yes/No
        bill_wise_value = "Yes" if enable_bill_wise else "No"
        cost_centers_value = "Yes" if enable_cost_centers else "No"
        inventory_value = "Yes" if enable_inventory else "No"
        
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Import Data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <IMPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>All Masters</REPORTNAME>
                 <STATICVARIABLES>
                    
                 </STATICVARIABLES>
            </REQUESTDESC>
            <REQUESTDATA>
                <TALLYMESSAGE xmlns:UDF="TallyUDF">
                    <COMPANY Action="Create">
                        <NAME>{company_name}</NAME>
                        <MAILINGNAME>{mailing_name}</MAILINGNAME>
                        {address_element}
                        {state_element}
                        {pincode_element}
                        {country_element}
                        {email_element}
                        <STARTINGFROM>{financial_year_from}</STARTINGFROM>
                        <BOOKSFROM>{books_from}</BOOKSFROM>
                        <BASECURRENCYSYMBOL>{base_currency_symbol}</BASECURRENCYSYMBOL>
                        <FORMALNAME>{base_currency_formal_name}</FORMALNAME> 
                        <ISBILLWISEON>{bill_wise_value}</ISBILLWISEON>
                        <ISCOSTCENTRESON>{cost_centers_value}</ISCOSTCENTRESON>
                        <ISINVENTORYON>{inventory_value}</ISINVENTORYON>
                    </COMPANY>
                </TALLYMESSAGE>
            </REQUESTDATA>
        </IMPORTDATA>
    </BODY>
</ENVELOPE>"""
        
        return self._send_request(xml_request)

    def configure_company(self, company_name: str, enable_inventory: Optional[bool] = None, 
                          enable_bill_wise: Optional[bool] = None, enable_cost_centers: Optional[bool] = None, 
                          enable_interest_calc: Optional[bool] = None) -> str:
        """
        Configure company features (F11 settings) in Tally.
        
        Args:
            company_name (str): Name of the company
            enable_inventory (bool, optional): Enable inventory
            enable_bill_wise (bool, optional): Enable bill-wise details
            enable_cost_centers (bool, optional): Enable cost centers
            enable_interest_calc (bool, optional): Enable interest calculation
            
        Returns:
            str: XML response confirming update
        """
        features = []
        if enable_inventory is not None:
            inventory_value = "Yes" if enable_inventory else "No"
            features.append(f"<ISINVENTORYENABLED>{inventory_value}</ISINVENTORYENABLED>")
            
        if enable_bill_wise is not None:
            bill_wise_value = "Yes" if enable_bill_wise else "No"
            features.append(f"<ISBILLWISEON>{bill_wise_value}</ISBILLWISEON>")
            
        if enable_cost_centers is not None:
            cost_centers_value = "Yes" if enable_cost_centers else "No"
            features.append(f"<ISCOSTCENTRESON>{cost_centers_value}</ISCOSTCENTRESON>")
            
        if enable_interest_calc is not None:
            interest_value = "Yes" if enable_interest_calc else "No"
            features.append(f"<ISINTERESTON>{interest_value}</ISINTERESTON>")
            
        if not features:
            raise TallyValidationError("No configuration parameters specified for update")
            
        features_xml = "\n".join(features)
        
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Import Data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <IMPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>All Masters</REPORTNAME>
                <STATICVARIABLES>
                    <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                </STATICVARIABLES>
            </REQUESTDESC>
            <REQUESTDATA>
                <TALLYMESSAGE xmlns:UDF="TallyUDF">
                    <COMPANY NAME="{company_name}" ACTION="Alter">
                        {features_xml}
                    </COMPANY>
                </TALLYMESSAGE>
            </REQUESTDATA>
        </IMPORTDATA>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def enable_gst(self, company_name: str, state_name: str, gst_registration_type: str = "Regular", 
                   gstin: Optional[str] = None, applicable_from: str = "20250401") -> str:
        """
        Enable GST for a company in Tally.
        
        Args:
            company_name (str): Name of the company
            state_name (str): State name
            gst_registration_type (str): GST registration type (default: 'Regular')
            gstin (str, optional): GST Identification Number
            applicable_from (str): GST applicable from date (format: YYYYMMDD)
            
        Returns:
            str: XML response confirming update
        """
        if gst_registration_type == "Regular" and not gstin:
            raise TallyValidationError("GSTIN is required for Regular GST registration type")
            
        gstin_element = f"<GSTIN>{gstin}</GSTIN>" if gstin else ""
        
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Import Data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <IMPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>All Masters</REPORTNAME>
                <STATICVARIABLES>
                    <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                </STATICVARIABLES>
            </REQUESTDESC>
            <REQUESTDATA>
                <TALLYMESSAGE xmlns:UDF="TallyUDF">
                    <COMPANY NAME="{company_name}" ACTION="Alter">
                        <ISGSTENABLED>Yes</ISGSTENABLED>
                        <STATENAME>{state_name}</STATENAME>
                        <GSTREGISTRATIONTYPE>{gst_registration_type}</GSTREGISTRATIONTYPE>
                        {gstin_element}
                        <APPLICABLEFROMGST>{applicable_from}</APPLICABLEFROMGST>
                        <SETALTERGSTDETAILS>Yes</SETALTERGSTDETAILS>
                        <HASSLABRATE>No</HASSLABRATE>
                        <HASLUTBOND>No</HASLUTBOND>
                    </COMPANY>
                </TALLYMESSAGE>
            </REQUESTDATA>
        </IMPORTDATA>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def delete_ledger(self, company_name: str, ledger_name: str) -> str:
        """
        Delete a ledger in Tally.
        
        Args:
            company_name (str): Name of the company
            ledger_name (str): Name of the ledger to delete
            
        Returns:
            str: XML response confirming deletion
        """
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Import Data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <IMPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>All Masters</REPORTNAME>
                <STATICVARIABLES>
                    <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                </STATICVARIABLES>
            </REQUESTDESC>
            <REQUESTDATA>
                <TALLYMESSAGE xmlns:UDF="TallyUDF">
                    <LEDGER NAME="{ledger_name}" ACTION="Delete">
                    </LEDGER>
                </TALLYMESSAGE>
            </REQUESTDATA>
        </IMPORTDATA>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def delete_stock_item(self, company_name: str, stock_item_name: str) -> str:
        """
        Delete a stock item in Tally.
        
        Args:
            company_name (str): Name of the company
            stock_item_name (str): Name of the stock item to delete
            
        Returns:
            str: XML response confirming deletion
        """
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Import Data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <IMPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>All Masters</REPORTNAME>
                <STATICVARIABLES>
                    <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                </STATICVARIABLES>
            </REQUESTDESC>
            <REQUESTDATA>
                <TALLYMESSAGE xmlns:UDF="TallyUDF">
                    <STOCKITEM NAME="{stock_item_name}" ACTION="Delete">
                    </STOCKITEM>
                </TALLYMESSAGE>
            </REQUESTDATA>
        </IMPORTDATA>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def update_unit(self, company_name: str, unit_name: str, decimal_places: Optional[int] = None, gst_uqc_code: Optional[str] = None) -> str:
        """
        Update a measurement unit in Tally.
        
        Args:
            company_name (str): Name of the company
            unit_name (str): Name of the unit to update
            decimal_places (int, optional): Number of decimal places
            gst_uqc_code (str, optional): GST UQC code
            
        Returns:
            str: XML response confirming update
        """
        elements = []
        if decimal_places is not None:
            elements.append(f"<DECIMALPLACES>{decimal_places}</DECIMALPLACES>")
        if gst_uqc_code is not None:
            elements.append(f"<ISGSTREPUOM>{gst_uqc_code}</ISGSTREPUOM>")
            
        if not elements:
            raise TallyValidationError("No update parameters specified for unit")
            
        elements_xml = "\n".join(elements)
        
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Import Data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <IMPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>All Masters</REPORTNAME>
                <STATICVARIABLES>
                    <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                </STATICVARIABLES>
            </REQUESTDESC>
            <REQUESTDATA>
                <TALLYMESSAGE xmlns:UDF="TallyUDF">
                    <UNIT NAME="{unit_name}" ACTION="Alter">
                        {elements_xml}
                    </UNIT>
                </TALLYMESSAGE>
            </REQUESTDATA>
        </IMPORTDATA>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def delete_unit(self, company_name: str, unit_name: str) -> str:
        """
        Delete a unit in Tally.
        
        Args:
            company_name (str): Name of the company
            unit_name (str): Name of the unit to delete
            
        Returns:
            str: XML response confirming deletion
        """
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Import Data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <IMPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>All Masters</REPORTNAME>
                <STATICVARIABLES>
                    <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                </STATICVARIABLES>
            </REQUESTDESC>
            <REQUESTDATA>
                <TALLYMESSAGE xmlns:UDF="TallyUDF">
                    <UNIT NAME="{unit_name}" ACTION="Delete">
                    </UNIT>
                </TALLYMESSAGE>
            </REQUESTDATA>
        </IMPORTDATA>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def create_group(self, company_name: str, group_name: str, parent_group: str, 
                     enable_bill_wise: Optional[bool] = None, is_addable: bool = True) -> str:
        """
        Create a new accounting group in Tally.
        
        Args:
            company_name (str): Name of the company
            group_name (str): Name of the group
            parent_group (str): Parent group name
            enable_bill_wise (bool, optional): Enable bill-wise details (None to inherit)
            is_addable (bool): Allow direct entries to this group (default: True)
            
        Returns:
            str: XML response confirming creation
        """
        bill_wise_element = ""
        if enable_bill_wise is not None:
            bill_wise_value = "Yes" if enable_bill_wise else "No"
            bill_wise_element = f"<ISBILLWISEON>{bill_wise_value}</ISBILLWISEON>"
            
        is_addable_value = "Yes" if is_addable else "No"
        
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Import Data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <IMPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>All Masters</REPORTNAME>
                <STATICVARIABLES>
                    <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                </STATICVARIABLES>
            </REQUESTDESC>
            <REQUESTDATA>
                <TALLYMESSAGE xmlns:UDF="TallyUDF">
                    <GROUP NAME="{group_name}" ACTION="Create">
                        <PARENT>{parent_group}</PARENT>
                        {bill_wise_element}
                        <ISADDABLE>{is_addable_value}</ISADDABLE>
                    </GROUP>
                </TALLYMESSAGE>
            </REQUESTDATA>
        </IMPORTDATA>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def update_group(self, company_name: str, group_name: str, parent_group: Optional[str] = None, 
                     enable_bill_wise: Optional[bool] = None, is_addable: Optional[bool] = None) -> str:
        """
        Update an existing accounting group in Tally.
        
        Args:
            company_name (str): Name of the company
            group_name (str): Name of the group to update
            parent_group (str, optional): New parent group name
            enable_bill_wise (bool, optional): Enable bill-wise details
            is_addable (bool, optional): Allow direct entries to this group
            
        Returns:
            str: XML response confirming update
        """
        elements = []
        if parent_group is not None:
            elements.append(f"<PARENT>{parent_group}</PARENT>")
        if enable_bill_wise is not None:
            bill_wise_value = "Yes" if enable_bill_wise else "No"
            elements.append(f"<ISBILLWISEON>{bill_wise_value}</ISBILLWISEON>")
        if is_addable is not None:
            is_addable_value = "Yes" if is_addable else "No"
            elements.append(f"<ISADDABLE>{is_addable_value}</ISADDABLE>")
            
        if not elements:
            raise TallyValidationError("No update parameters specified for group")
            
        elements_xml = "\n".join(elements)
        
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Import Data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <IMPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>All Masters</REPORTNAME>
                <STATICVARIABLES>
                    <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                </STATICVARIABLES>
            </REQUESTDESC>
            <REQUESTDATA>
                <TALLYMESSAGE xmlns:UDF="TallyUDF">
                    <GROUP NAME="{group_name}" ACTION="Alter">
                        {elements_xml}
                    </GROUP>
                </TALLYMESSAGE>
            </REQUESTDATA>
        </IMPORTDATA>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def delete_group(self, company_name: str, group_name: str) -> str:
        """
        Delete an accounting group in Tally.
        
        Args:
            company_name (str): Name of the company
            group_name (str): Name of the group to delete
            
        Returns:
            str: XML response confirming deletion
        """
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Import Data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <IMPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>All Masters</REPORTNAME>
                <STATICVARIABLES>
                    <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                </STATICVARIABLES>
            </REQUESTDESC>
            <REQUESTDATA>
                <TALLYMESSAGE xmlns:UDF="TallyUDF">
                    <GROUP NAME="{group_name}" ACTION="Delete">
                    </GROUP>
                </TALLYMESSAGE>
            </REQUESTDATA>
        </IMPORTDATA>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def create_stock_item(self, name: str, base_unit: str, opening_balance: float = 0.0, hsn_code: Optional[str] = None, gst_rate: Optional[float] = None) -> str:
        """
        Create a new stock item in Tally with optional GST rates.
        
        Args:
            name (str): Name of the stock item
            base_unit (str): Base unit for the stock item (e.g., 'Nos', 'Kg')
            opening_balance (float): Opening balance quantity (default: 0.0)
            hsn_code (str, optional): HSN code for the item
            gst_rate (float, optional): GST rate percentage (e.g., 18.0)
            
        Returns:
            str: XML response confirming creation
        """
        gst_details = ""
        if hsn_code and gst_rate:
            half_rate = gst_rate / 2
            gst_details = f"""
            <GSTAPPLICABLE>&#4; Applicable</GSTAPPLICABLE>
            <GSTDETAILS.LIST>
                <APPLICABLEFROM>20200401</APPLICABLEFROM>
                <CALCULATIONTYPE>On Value</CALCULATIONTYPE>
                <HSNCODE>{hsn_code}</HSNCODE>
                <TAXABILITY>Taxable</TAXABILITY>
                <STATEWISEDETAILS.LIST>
                    <STATENAME>&#4; Any</STATENAME>
                    <RATEDETAILS.LIST>
                        <GSTRATEDUTYHEAD>Central Tax</GSTRATEDUTYHEAD>
                        <GSTRATEVALUATIONTYPE>Based on Value</GSTRATEVALUATIONTYPE>
                        <GSTRATE> {half_rate}</GSTRATE>
                    </RATEDETAILS.LIST>
                    <RATEDETAILS.LIST>
                        <GSTRATEDUTYHEAD>State Tax</GSTRATEDUTYHEAD>
                        <GSTRATEVALUATIONTYPE>Based on Value</GSTRATEVALUATIONTYPE>
                        <GSTRATE> {half_rate}</GSTRATE>
                    </RATEDETAILS.LIST>
                    <RATEDETAILS.LIST>
                        <GSTRATEDUTYHEAD>Integrated Tax</GSTRATEDUTYHEAD>
                        <GSTRATEVALUATIONTYPE>Based on Value</GSTRATEVALUATIONTYPE>
                        <GSTRATE> {gst_rate}</GSTRATE>
                    </RATEDETAILS.LIST>
                    <RATEDETAILS.LIST>
                        <GSTRATEDUTYHEAD>Cess</GSTRATEDUTYHEAD>
                        <GSTRATEVALUATIONTYPE>Based on Value</GSTRATEVALUATIONTYPE>
                    </RATEDETAILS.LIST>
                </STATEWISEDETAILS.LIST>
            </GSTDETAILS.LIST>"""
        
        xml_request = f"""<ENVELOPE>
        <HEADER>
            <TALLYREQUEST>Import Data</TALLYREQUEST>
        </HEADER>
        <BODY>
            <IMPORTDATA>
                <REQUESTDESC>
                    <REPORTNAME>All Masters</REPORTNAME>
                </REQUESTDESC>
                <REQUESTDATA>
                    <TALLYMESSAGE xmlns:UDF="TallyUDF">
                        <STOCKITEM Action="Create">
                            <NAME>{name}</NAME>
                            <BASEUNITS>{base_unit}</BASEUNITS>
                            <OPENINGBALANCE>{opening_balance}</OPENINGBALANCE>
                            {gst_details}
                        </STOCKITEM>
                    </TALLYMESSAGE>
                </REQUESTDATA>
            </IMPORTDATA>
        </BODY>
    </ENVELOPE>"""
        return self._send_request(xml_request)

    def create_unit(self, name: str, is_simple_unit: bool = True) -> str:
        """
        Create a new measurement unit in Tally.
        
        Args:
            name (str): Name of the unit (e.g., 'Nos', 'Kg')
            is_simple_unit (bool): Whether it is a simple unit (default: True)
            
        Returns:
            str: XML response confirming creation
        """
        is_simple = "true" if is_simple_unit else "false"
        
        xml_request = f"""<ENVELOPE>
        <HEADER>
            <TALLYREQUEST>Import Data</TALLYREQUEST>
        </HEADER>
        <BODY>
            <IMPORTDATA>
                <REQUESTDESC>
                    <REPORTNAME>All Masters</REPORTNAME>
                </REQUESTDESC>
                <REQUESTDATA>
                    <TALLYMESSAGE xmlns:UDF="TallyUDF">
                        <UNIT Action="Create">
                            <ISSIMPLEUNIT>{is_simple}</ISSIMPLEUNIT>
                            <NAME>{name}</NAME>
                        </UNIT>
                    </TALLYMESSAGE>
                </REQUESTDATA>
            </IMPORTDATA>
        </BODY>
    </ENVELOPE>"""
        return self._send_request(xml_request)

    # -------------------- Voucher Operations --------------------

    def create_receipt_voucher(self, party_ledger_name: str, amount: float, date: Optional[str] = None, narration: str = "", voucher_number: Optional[str] = None) -> str:
        """
        Create a receipt voucher in Tally (Dr Cash, Cr Party).
        
        Args:
            party_ledger_name (str): Name of the party ledger
            amount (float): Amount to be received
            date (str, optional): Voucher date in format YYYYMMDD. Default: Today
            narration (str): Narration for the voucher
            voucher_number (str, optional): Voucher number
            
        Returns:
            str: XML response confirming creation
        """
        if not date:
            date = datetime.now().strftime("%Y%m%d")
        
        voucher_number_element = f"<VOUCHERNUMBER>{voucher_number}</VOUCHERNUMBER>" if voucher_number else "<VOUCHERNUMBER></VOUCHERNUMBER>"
        
        xml_request = f"""<ENVELOPE>
        <HEADER>
            <TALLYREQUEST>Import Data</TALLYREQUEST>
        </HEADER>
        <BODY>
            <IMPORTDATA>
                <REQUESTDESC>
                    <REPORTNAME>All Masters</REPORTNAME>
                </REQUESTDESC>
                <REQUESTDATA>
                    <TALLYMESSAGE xmlns:UDF="TallyUDF">
                        <VOUCHER ACTION="Create" VCHTYPE=" Receipt ">
                            <VOUCHERTYPENAME>Receipt</VOUCHERTYPENAME>
                            <DATE>{date}</DATE>
                            {voucher_number_element}
                            <PARTYLEDGERNAME>{party_ledger_name}</PARTYLEDGERNAME>
                            <NARRATION>{narration}</NARRATION>
                            <EFFECTIVEDATE>{date}</EFFECTIVEDATE>
                            <ALLLEDGERENTRIES.LIST>
                                <LEDGERNAME>{party_ledger_name}</LEDGERNAME>
                                <REMOVEZEROENTRIES>NO</REMOVEZEROENTRIES>
                                <LEDGERFROMITEM>NO</LEDGERFROMITEM>
                                <ISDEEMEDPOSITIVE>NO</ISDEEMEDPOSITIVE>
                                <AMOUNT>{amount}</AMOUNT>
                            </ALLLEDGERENTRIES.LIST>
                            <ALLLEDGERENTRIES.LIST>
                                <LEDGERNAME>Cash</LEDGERNAME>
                                <REMOVEZEROENTRIES>NO</REMOVEZEROENTRIES>
                                <LEDGERFROMITEM>NO</LEDGERFROMITEM>
                                <ISDEEMEDPOSITIVE>YES</ISDEEMEDPOSITIVE>
                                <AMOUNT>-{amount}</AMOUNT>
                            </ALLLEDGERENTRIES.LIST>
                        </VOUCHER>
                    </TALLYMESSAGE>
                </REQUESTDATA>
            </IMPORTDATA>
        </BODY>
    </ENVELOPE>"""
        return self._send_request(xml_request)

    def create_journal_voucher(self, company_name: str, entries: List[Dict[str, Any]], date: Optional[str] = None, voucher_number: Optional[str] = None, narration: str = "") -> str:
        """
        Create a journal voucher in Tally with multiple Debit/Credit ledger entries.
        
        Args:
            company_name (str): Name of the company
            entries (list): List of dictionaries containing keys:
                            - 'ledger_name' (str): Name of the ledger
                            - 'is_debit' (bool): True for debit, False for credit
                            - 'amount' (float): Positive value representing amount
            date (str, optional): Voucher date in format YYYYMMDD. Default: Today
            voucher_number (str, optional): Voucher number
            narration (str): Narration for the voucher
            
        Returns:
            str: XML response confirming creation
        """
        if not date:
            date = datetime.now().strftime("%Y%m%d")
        
        voucher_number_element = f"<VOUCHERNUMBER>{voucher_number}</VOUCHERNUMBER>" if voucher_number else ""
        
        ledger_entries = []
        for entry in entries:
            is_deemed_positive = "Yes" if entry.get('is_debit', True) else "No"
            amount = float(entry.get('amount', 0.0))
            amount_value = -amount if entry.get('is_debit', True) else amount
            
            ledger_entry = f"""<ALLLEDGERENTRIES.LIST>
                <LEDGERNAME>{entry.get('ledger_name', '')}</LEDGERNAME>
                <ISDEEMEDPOSITIVE>{is_deemed_positive}</ISDEEMEDPOSITIVE>
                <AMOUNT>{amount_value}</AMOUNT>
            </ALLLEDGERENTRIES.LIST>"""
            ledger_entries.append(ledger_entry)
        
        ledger_entries_xml = "\n".join(ledger_entries)
        
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Import Data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <IMPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>Vouchers</REPORTNAME>
                <STATICVARIABLES>
                    <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                </STATICVARIABLES>
            </REQUESTDESC>
            <REQUESTDATA>
                <TALLYMESSAGE xmlns:UDF="TallyUDF">
                    <VOUCHER VCHTYPE="Journal" ACTION="Create">
                        <DATE>{date}</DATE>
                        <VOUCHERTYPENAME>Journal</VOUCHERTYPENAME>
                        {voucher_number_element}
                        <NARRATION>{narration}</NARRATION>
                        <PERSISTEDVIEW>Accounting Voucher View</PERSISTEDVIEW>
                        {ledger_entries_xml}
                    </VOUCHER>
                </TALLYMESSAGE>
            </REQUESTDATA>
        </IMPORTDATA>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def update_voucher(self, company_name: str, master_id: str, narration: Optional[str] = None, voucher_type: Optional[str] = None) -> str:
        """
        Update a voucher in Tally using its master ID (e.g. alter narration or type).
        
        Args:
            company_name (str): Name of the company
            master_id (str): Master ID of the voucher
            narration (str, optional): New narration for the voucher
            voucher_type (str, optional): New Voucher type name
            
        Returns:
            str: XML response confirming update
        """
        elements = []
        if narration is not None:
            elements.append(f"<NARRATION>{narration}</NARRATION>")
        if voucher_type is not None:
            elements.append(f"<VOUCHERTYPENAME>{voucher_type}</VOUCHERTYPENAME>")
            
        if not elements:
            raise TallyValidationError("No update parameters specified for voucher")
            
        elements_xml = "\n".join(elements)
        
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Import Data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <IMPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>Vouchers</REPORTNAME>
                <STATICVARIABLES>
                    <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                </STATICVARIABLES>
            </REQUESTDESC>
            <REQUESTDATA>
                <TALLYMESSAGE xmlns:UDF="TallyUDF">
                    <VOUCHER ACTION="Alter">
                        <MASTERID>{master_id}</MASTERID>
                        {elements_xml}
                    </VOUCHER>
                </TALLYMESSAGE>
            </REQUESTDATA>
        </IMPORTDATA>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def cancel_voucher(self, company_name: str, master_id: str) -> str:
        """
        Cancel a voucher in Tally using its Master ID.
        
        Args:
            company_name (str): Name of the company
            master_id (str): Master ID of the voucher to cancel
            
        Returns:
            str: XML response confirming cancellation
        """
        xml_request = f"""<ENVELOPE>
    <HEADER>
        <TALLYREQUEST>Import Data</TALLYREQUEST>
    </HEADER>
    <BODY>
        <IMPORTDATA>
            <REQUESTDESC>
                <REPORTNAME>Vouchers</REPORTNAME>
                <STATICVARIABLES>
                    <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                </STATICVARIABLES>
            </REQUESTDESC>
            <REQUESTDATA>
                <TALLYMESSAGE xmlns:UDF="TallyUDF">
                    <VOUCHER ACTION="Cancel">
                        <MASTERID>{master_id}</MASTERID>
                    </VOUCHER>
                </TALLYMESSAGE>
            </REQUESTDATA>
        </IMPORTDATA>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    # -------------------- Administrative --------------------

    def get_license_info(self) -> str:
        """
        Get Tally license and system information.
        
        Returns:
            str: XML response with license details
        """
        xml_request = """<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>LicenseInfo</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES />
            <TDL>
                <TDLMESSAGE>
                    <OBJECT NAME="LicenseInfo">
                        <LOCALFORMULA>IsEducationalMode:  $$LicenseInfo:IsEducationalMode</LOCALFORMULA>
                        <LOCALFORMULA>IsSilver: $$LicenseInfo:IsSilver</LOCALFORMULA>
                        <LOCALFORMULA>IsGold: $$LicenseInfo:IsGold</LOCALFORMULA>
                        <LOCALFORMULA>PlanName: If $$LicenseInfo:IsEducationalMode Then "Educational Version" ELSE  If $$LicenseInfo:IsSilver Then "Silver" ELSE  If $$LicenseInfo:IsGold Then "Gold" else ""</LOCALFORMULA>
                        <LOCALFORMULA>SerialNumber: $$LicenseInfo:SerialNumber</LOCALFORMULA>
                        <LOCALFORMULA>AccountId:$$LicenseInfo:AccountID</LOCALFORMULA>
                        <LOCALFORMULA>IsIndian: $$LicenseInfo:IsIndian</LOCALFORMULA>
                        <LOCALFORMULA>RemoteSerialNumber: $$LicenseInfo:RemoteSerialNumber</LOCALFORMULA>
                        <LOCALFORMULA>IsRemoteAccessMode: $$LicenseInfo:IsRemoteAccessMode</LOCALFORMULA>
                        <LOCALFORMULA>IsLicClientMode: $$LicenseInfo:IsLicClientMode</LOCALFORMULA>
                        <LOCALFORMULA>AdminMailId:$$LicenseInfo:AdminEmailID</LOCALFORMULA>
                        <LOCALFORMULA>IsAdmin:$$LicenseInfo:IsAdmin</LOCALFORMULA>
                        <LOCALFORMULA>ApplicationPath:$$SysInfo:ApplicationPath</LOCALFORMULA>
                        <LOCALFORMULA>DataPath:##SVCurrentPath</LOCALFORMULA>
                        <LOCALFORMULA>UserLevel:$$cmpusername</LOCALFORMULA>
                    </OBJECT>
                    <COLLECTION NAME="LicenseInfo">
                        <OBJECTS>LicenseInfo</OBJECTS>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self._send_request(xml_request)

    def list_tally_companies(self) -> Optional[List[str]]:
        """
        Retrieves a list of all companies loaded in Tally.
        
        Returns:
            list: A list of company names, or None if connection fails.
        """
        headers = {'Content-Type': 'application/xml'}
        request_xml = """
        <ENVELOPE>
            <HEADER>
                <VERSION>1</VERSION>
                <TALLYREQUEST>Export</TALLYREQUEST>
                <TYPE>Collection</TYPE>
                <ID>List of Companies</ID>
            </HEADER>
            <BODY>
                <DESC>
                    <STATICVARIABLES>
                        <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
                    </STATICVARIABLES>
                    <FETCHLIST>
                    <FETCH>Name</FETCH>
                    </FETCHLIST>
                </DESC>
            </BODY>
        </ENVELOPE>
        """
        try:
            response = requests.post(self.endpoint, data=request_xml.encode('utf-8'), headers=headers, timeout=20)
            response_xml = response.text
            if not response_xml or not response_xml.strip().startswith('<ENVELOPE>'):
                return None

            companies = []
            try:
                root = ET.fromstring(response_xml)
                status = root.findtext('.//HEADER/STATUS')
                if status and status.strip() != '1':
                    return None

                name_elements = root.findall('.//COLLECTION/COMPANY/NAME')
                if not name_elements:
                    name_elements = root.findall('.//NAME')

                for name_element in name_elements:
                    if name_element.text:
                        companies.append(name_element.text.strip())

                return sorted(list(set(companies)))
            except ET.ParseError:
                return None
        except requests.exceptions.RequestException:
            return None

    def select_tally_company(self, company_name: str) -> bool:
        """
        Selects a specific company in Tally by setting it in the active context.
        
        Args:
            company_name (str): The exact name of the company to select.
            
        Returns:
            bool: True if company selected successfully, False otherwise.
        """
        headers = {'Content-Type': 'application/xml'}
        request_xml = f"""
        <ENVELOPE>
            <HEADER>
                <VERSION>1</VERSION>
                <TALLYREQUEST>Export</TALLYREQUEST>
                <TYPE>Data</TYPE>
                <ID>Trial Balance</ID>
            </HEADER>
            <BODY>
                <DESC>
                    <STATICVARIABLES>
                        <SVCURRENTCOMPANY>{company_name}</SVCURRENTCOMPANY>
                        <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
                    </STATICVARIABLES>
                </DESC>
            </BODY>
        </ENVELOPE>
        """
        try:
            response = requests.post(self.endpoint, data=request_xml.encode('utf-8'), headers=headers, timeout=25)
            response_xml = response.text

            # Empty Envelope means success for Tally company selection
            if response_xml.strip() == "<ENVELOPE></ENVELOPE>":
                return True
            return False
        except requests.exceptions.RequestException:
            return False

    # -------------------- Utility --------------------

    def parse_xml_response(self, xml_response: str) -> Dict[str, Any]:
        """
        Parse XML response from Tally into a Python dictionary.
        
        Args:
            xml_response (str): XML response string
            
        Returns:
            Dict[str, Any]: Parsed XML response as dictionary
            
        Raises:
            TallyXMLError: If XML parsing fails
        """
        try:
            root = ET.fromstring(xml_response)
            result = {}
            
            # Basic parsing - extract all text content
            for elem in root.iter():
                if elem.text and elem.text.strip():
                    result[elem.tag] = elem.text.strip()
                    
            return result
        except ET.ParseError as e:
            raise TallyXMLError(f"Failed to parse XML response: {str(e)}")
        except Exception as e:
            raise TallyXMLError(f"Unexpected error parsing XML: {str(e)}")
