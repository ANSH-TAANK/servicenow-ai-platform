"""
Incident Short Description Templates

Purpose:
- Centralize standardized ServiceNow incident titles.
- Provide fallback titles for known incident classifications.
- Keep business rules separate from business logic.
"""

SHORT_DESCRIPTION_TEMPLATES = {
    # ========================================================
    # Network
    # ========================================================
    ("network", "vpn"): "VPN Connection Failure",
    ("network", "wifi"): "Wi-Fi Connectivity Issue",
    ("network", "wireless"): "Wireless Network Connectivity Issue",
    ("network", "lan"): "Local Network Connectivity Issue",
    ("network", "dns"): "DNS Resolution Failure",
    ("network", "dhcp"): "DHCP Address Assignment Failure",
    ("network", "ip address"): "IP Address Configuration Issue",
    # ========================================================
    # Hardware
    # ========================================================
    ("hardware", "laptop"): "Laptop Hardware Issue",
    ("hardware", "printer"): "Printer Malfunction",
    ("hardware", "monitor"): "Display Hardware Issue",
    ("hardware", "cpu"): "CPU Hardware Issue",
    ("hardware", "disk"): "Disk Storage Issue",
    ("hardware", "keyboard"): "Keyboard Malfunction",
    ("hardware", "memory"): "Memory Hardware Issue",
    ("hardware", "mouse"): "Mouse Malfunction",
    # ========================================================
    # Software
    # ========================================================
    ("software", "office"): "Microsoft Office Issue",
    ("software", "browser"): "Web Browser Issue",
    ("software", "application"): "Software Application Issue",
    ("software", "os"): "Operating System Issue",
    ("software", "operating system"): "Operating System Issue",
    ("software", "email"): "Email Application Issue",
    # ========================================================
    # Database
    # ========================================================
    ("database", "db2"): "DB2 Database Issue",
    ("database", "oracle"): "Oracle Database Issue",
    ("database", "sql server"): "SQL Server Database Issue",
    ("database", "ms sql server"): "SQL Server Database Issue",
    # ========================================================
    # Inquiry / Help
    # ========================================================
    ("inquiry", "antivirus"): "Antivirus Support Request",
    ("inquiry", "email"): "Email Support Request",
    ("inquiry", "internal application"): "Internal Application Support Request",
    # ========================================================
    # Password Reset
    # ========================================================
    ("password_reset", ""): "Password Reset Required",
    ("password reset", ""): "Password Reset Required",
    ("password reset", "password reset"): "Password Reset Required",
    ("user account", "password reset"): "Password Reset Required",
    # ========================================================
    # Legacy AI Classifications
    # ========================================================
    ("email", "outlook"): "Microsoft Outlook Issue",
    ("email", "delivery"): "Email Delivery Issue",
    ("access", "password"): "Password Reset Required",
    ("access", "account"): "User Account Access Issue",
}
