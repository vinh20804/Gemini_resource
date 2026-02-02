# config/selectors.py

# config/selectors.py

# config/selectors.py

GEMINI_CONFIG = {
    "URL": "https://gemini.google.com/app",
    "INPUT_BOX": "div.rich-textarea, div[contenteditable='true'][role='textbox']",
    
    # --- TOOL & DEEP RESEARCH ---
    "TOOL_BUTTON": "//button[.//mat-icon[@data-mat-icon-name='page_info']]",
    # "TTOOL_BUTTON": "/html/body/chat-app/main/side-navigation-v2/bard-sidenav-container/bard-sidenav-content/div[2]/div/div[2]/chat-window/div/input-container/div/input-area-v2/div/div/div[2]/toolbox-drawer/div/div/button",
    "DEEP_RESEARCH_OPTION": "//button[.//mat-icon[@data-mat-icon-name='travel_explore']]",
    
    # --- NGUỒN ---
    "SOURCE_BUTTON": "//button[.//div[contains(@class, 'chip-text') and (contains(text(), 'Nguồn') or contains(text(), 'Sources'))]]",
    "SOURCE_CHECKBOX_SEARCH": "//div[@role='menuitemcheckbox' and (@aria-label='Tìm kiếm' or @aria-label='Google Search' or @aria-label='Search')]",
    "SOURCE_CHECKBOX_GMAIL":  "//div[@role='menuitemcheckbox' and (@aria-label='Gmail')]",
    "SOURCE_CHECKBOX_DRIVE":  "//div[@role='menuitemcheckbox' and (@aria-label='Drive' or @aria-label='Google Drive')]",
    "SOURCE_CHECKBOX_CHAT":   "//div[@role='menuitemcheckbox' and (@aria-label='Trò chuyện' or @aria-label='Google Chat' or @aria-label='Chat')]",
    
    # --- UPLOAD ---
    "UPLOAD_TRIGGER_BUTTON": "//button[.//mat-icon[@data-mat-icon-name='upload']]",
    "FILE_INPUT_HIDDEN": "input[type='file']",

    # --- ACTION BUTTONS ---
    "SEND_BUTTON": "//button[.//mat-icon[@data-mat-icon-name='send']]",
    "START_RESEARCH_BUTTON": "//button[@data-test-id='confirm-button']",
    
    # Nút Stop (Hình vuông) - Dấu hiệu đang chạy
    "STOP_BUTTON": "//button[.//mat-icon[@data-mat-icon-name='stop']]",

    "EXPORT_MENU_BUTTON": "//button[@data-test-id='export-menu-button']",
    
    # Selector dự phòng: Dùng aria-label (Tiếng Việt hoặc Tiếng Anh)
    "EXPORT_MENU_BUTTON_ALT": "//button[contains(@aria-label, 'Chia sẻ') or contains(@aria-label, 'Share') or contains(@aria-label, 'Export')]",
    
    # Nút Export Docs
    "EXPORT_MENU_BUTTON": "//button[@data-test-id='export-menu-button']",
    
    # [CẬP NHẬT QUAN TRỌNG] Selector chính xác theo HTML bạn gửi
    "EXPORT_TO_DOCS_BUTTON": "//button[@data-test-id='export-to-docs-button']",
    
    # Selector dự phòng: Tìm theo chữ "Docs" hoặc "Tài liệu" nằm trong thẻ span
    "EXPORT_TO_DOCS_BUTTON_ALT": "//button[@role='menuitem']//span[contains(text(), 'Docs') or contains(text(), 'Tài liệu')]",
    
    "WAIT_TIME": 120
}


# VIDEO_CONFIGS = {
#     "GEMINI_URL" : "https://gemini.google.com/gem/1Ucou1eHykerOKmfO5BwO7QYzEmPyt5Ym?usp=sharing"
# }