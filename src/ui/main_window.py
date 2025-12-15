"""
CTRL_V_Viva - 메인 윈도우
메인 UI 창과 전체적인 사용자 인터페이스를 관리하는 모듈
"""

import sys
import os
from pathlib import Path
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QRadioButton, QButtonGroup, QStatusBar,
    QMessageBox, QSplitter, QFrame, QGroupBox, QComboBox, QSpinBox,
    QFormLayout, QCheckBox, QLineEdit
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QFont, QColor

# 프로젝트 경로 설정
sys.path.append(str(Path(__file__).parent.parent))

from core.clipboard_manager import ClipboardManager
from core.config_manager import ConfigManager
from core.data_validator import DataValidator
from core.keyboard_hook import KeyboardManager
from core.paste_controller import PasteController, PasteDirection, AfterPasteAction
from core.logger import log_info, log_error, log_debug, log_warning
from ui.data_grid import DataGridWidget


class MainWindow(QMainWindow):
    """메인 윈도우 클래스"""
    
    # 시그널 정의
    data_loaded = pyqtSignal(bool)  # 데이터 로드 완료
    paste_completed = pyqtSignal(int, int)  # 붙여넣기 완료 (행, 열)
    
    def __init__(self):
        super().__init__()
        log_info("Initializing MainWindow", "UI")
        
        # 핵심 모듈 초기화
        try:
            log_debug("Creating clipboard manager", "UI")
            self.clipboard_manager = ClipboardManager()
            
            log_debug("Creating config manager", "UI")
            self.config_manager = ConfigManager()
            
            log_debug("Creating data validator", "UI")
            self.data_validator = DataValidator()
            
            log_debug("Creating keyboard manager", "UI")
            self.keyboard_manager = KeyboardManager()
            
            log_debug("Creating paste controller", "UI")
            self.paste_controller = PasteController()
            
            log_info("All core modules initialized successfully", "UI")
        except Exception as e:
            log_error("Failed to initialize core modules", "UI", e)
            raise
        
        # UI 상태 변수
        self.is_data_loaded = False
        self.current_paste_position = {"row": 0, "col": 0}
        self.paste_direction = "horizontal"
        self.sequential_data = []
        self.paste_index = 0
        
        # UI 초기화
        self.init_ui()
        self.load_settings()
        self.setup_connections()
        
    
    def init_ui(self):
        """UI 초기화"""
        self.setWindowTitle("CTRL_V_Viva v1.1.2")
        self.setMinimumSize(650, 900)
        
        # 기본 폰트 설정 (10px 기준)
        base_font = QFont()
        base_font.setPointSize(10)
        self.setFont(base_font)
        
        # 중앙 위젯
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 메인 레이아웃
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # 상단 컨트롤 패널
        self.create_control_panel(main_layout)
        
        # 방향 선택 패널
        self.create_direction_panel(main_layout)
        
        # 데이터 그리드 영역
        self.create_data_area(main_layout)
        
        # 상태바
        self.create_status_bar()
        
        # 메뉴바 (추후 구현)
        # self.create_menu_bar()
    
    def create_control_panel(self, parent_layout):
        """상단 컨트롤 버튼 패널 생성"""
        control_frame = QFrame()
        control_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        control_layout = QHBoxLayout(control_frame)
        
        # 가져오기 버튼
        self.load_button = QPushButton("가져오기")
        self.load_button.setMinimumHeight(50)
        self.load_button.setMinimumWidth(240)  # 폭 2배로 증가
        self.load_button.setStyleSheet("background-color: #DDDDDD; font-size: 12px; font-weight: bold;")  # 주요 버튼은 12px
        self.load_button.setToolTip("클립보드에서 엑셀 데이터를 가져옵니다")
        self.load_button.clicked.connect(self.load_clipboard_data)
        
        # 클립보드 비우기 버튼
        self.clear_button = QPushButton("비우기")
        self.clear_button.setMinimumHeight(50)
        self.clear_button.setMinimumWidth(240)  # 폭 2배로 증가
        self.clear_button.setStyleSheet("background-color: #DDDDDD; font-size: 12px; font-weight: bold;")  # 주요 버튼은 12px
        self.clear_button.setToolTip("시스템 클립보드를 비웁니다")
        self.clear_button.clicked.connect(self.clear_clipboard)
        
        # 중앙정렬과 간격 조정
        control_layout.addStretch()
        control_layout.addWidget(self.load_button)
        control_layout.addSpacing(100)
        control_layout.addWidget(self.clear_button)
        control_layout.addStretch()
        
        parent_layout.addWidget(control_frame)
    
    def create_direction_panel(self, parent_layout):
        """방향 선택 및 붙여넣기 설정 패널 생성"""
        settings_group = QGroupBox("붙여넣기 설정")
        settings_group.setStyleSheet("QGroupBox { font-size: 11px; font-weight: bold; }")
        settings_main_layout = QVBoxLayout(settings_group)
        
        # 첫 번째 행: 방향 설정
        direction_layout = QHBoxLayout()
        
        # 라디오 버튼 그룹
        self.direction_group = QButtonGroup()
        
        direction_label = QLabel("방향:")
        direction_label.setMinimumWidth(60)
        direction_label.setStyleSheet("font-size: 10px;")
        
        self.horizontal_radio = QRadioButton("가로 (탭)")
        self.horizontal_radio.setChecked(True)
        self.horizontal_radio.setToolTip("가로 방향 - 탭으로 구분하여 붙여넣기")
        self.horizontal_radio.setStyleSheet("font-size: 10px;")

        self.vertical_radio = QRadioButton("세로 (엔터)")
        self.vertical_radio.setToolTip("세로 방향 - 엔터로 구분하여 붙여넣기")
        self.vertical_radio.setStyleSheet("font-size: 10px;")

        self.direction_group.addButton(self.horizontal_radio, 0)
        self.direction_group.addButton(self.vertical_radio, 1)

        direction_layout.addWidget(direction_label)
        direction_layout.addWidget(self.horizontal_radio)
        direction_layout.addWidget(self.vertical_radio)
        direction_layout.addStretch()
        
        # 두 번째 행: 붙여넣기 후 동작
        action_layout = QHBoxLayout()
        
        # 붙여넣기 후 동작 설정
        action_label = QLabel("붙여넣기 후:")
        action_label.setMinimumWidth(80)
        action_label.setStyleSheet("font-size: 10px;")
        
        # 라디오 버튼 그룹 (after paste action)
        self.after_paste_group = QButtonGroup()
        
        self.after_paste_none = QRadioButton("없음")
        self.after_paste_none.setToolTip("붙여넣기 후 추가 동작 없음")
        self.after_paste_none.setStyleSheet("font-size: 10px;")
        
        self.after_paste_tab = QRadioButton("Tab 키")
        self.after_paste_tab.setToolTip("붙여넣기 후 Tab 키 자동 입력")
        self.after_paste_tab.setStyleSheet("font-size: 10px;")
        
        self.after_paste_enter = QRadioButton("Enter 키")
        self.after_paste_enter.setToolTip("붙여넣기 후 Enter 키 자동 입력")
        self.after_paste_enter.setChecked(True)  # 기본값
        self.after_paste_enter.setStyleSheet("font-size: 10px;")

        self.after_paste_space = QRadioButton("Space 키")
        self.after_paste_space.setToolTip("붙여넣기 후 Space 키 자동 입력 (텍스트 상자용)")
        self.after_paste_space.setStyleSheet("font-size: 10px;")

        self.after_paste_group.addButton(self.after_paste_none, 0)
        self.after_paste_group.addButton(self.after_paste_tab, 1)
        self.after_paste_group.addButton(self.after_paste_enter, 2)
        self.after_paste_group.addButton(self.after_paste_space, 3)
        
        # 라디오 버튼 변경 시그널 연결
        self.after_paste_group.idToggled.connect(self.on_after_paste_changed)
        
        action_layout.addWidget(action_label)
        action_layout.addWidget(self.after_paste_none)
        action_layout.addWidget(self.after_paste_tab)
        action_layout.addWidget(self.after_paste_enter)
        action_layout.addWidget(self.after_paste_space)
        action_layout.addStretch()
        
        # 세 번째 행: 딜레이 설정들
        delay_layout = QHBoxLayout()
        
        # 중복 입력 방지 딜레이
        duplicate_delay_label = QLabel("중복 방지:")
        duplicate_delay_label.setMinimumWidth(80)
        duplicate_delay_label.setToolTip("연속된 Ctrl+V 입력을 무시할 시간 간격")
        duplicate_delay_label.setStyleSheet("font-size: 10px;")
        
        self.delay_spinbox = QSpinBox()
        self.delay_spinbox.setRange(1, 5000)  # 1ms ~ 5초
        self.delay_spinbox.setSuffix(" ms")
        self.delay_spinbox.setValue(10)  # 기본값 10ms
        self.delay_spinbox.setMinimumWidth(80)
        self.delay_spinbox.setToolTip("연속된 Ctrl+V 입력을 무시할 시간 간격 (최소 1ms)")
        self.delay_spinbox.valueChanged.connect(self.on_delay_changed)
        self.delay_spinbox.setKeyboardTracking(False)
        self.delay_spinbox.setButtonSymbols(QSpinBox.ButtonSymbols.UpDownArrows)
        self.delay_spinbox.setStyleSheet("font-size: 10px;")
        
        # 붙여넣기 후 동작 딜레이
        after_paste_delay_label = QLabel("동작 전:")
        after_paste_delay_label.setMinimumWidth(60)
        after_paste_delay_label.setToolTip("붙여넣기 후 TAB/ENTER 키를 누르기 전 대기 시간")
        after_paste_delay_label.setStyleSheet("font-size: 10px;")
        
        self.after_paste_delay_spinbox = QSpinBox()
        self.after_paste_delay_spinbox.setRange(1, 1000)  # 1ms ~ 1초
        self.after_paste_delay_spinbox.setSuffix(" ms")
        self.after_paste_delay_spinbox.setValue(10)  # 기본값 10ms
        self.after_paste_delay_spinbox.setMinimumWidth(80)
        self.after_paste_delay_spinbox.setToolTip("붙여넣기 후 TAB/ENTER 키를 누르기 전 대기 시간")
        self.after_paste_delay_spinbox.valueChanged.connect(self.on_after_paste_delay_changed)
        self.after_paste_delay_spinbox.setKeyboardTracking(False)
        self.after_paste_delay_spinbox.setButtonSymbols(QSpinBox.ButtonSymbols.UpDownArrows)
        self.after_paste_delay_spinbox.setStyleSheet("font-size: 10px;")
        
        delay_layout.addWidget(duplicate_delay_label)
        delay_layout.addWidget(self.delay_spinbox)
        delay_layout.addWidget(after_paste_delay_label)
        delay_layout.addWidget(self.after_paste_delay_spinbox)
        delay_layout.addStretch()
        
        # 네 번째 행: 자동 가져오기 설정
        auto_import_layout = QHBoxLayout()
        
        self.auto_import_checkbox = QCheckBox("Ctrl+C 연속 입력 시 자동 가져오기")
        self.auto_import_checkbox.setToolTip("Ctrl키를 누른 상태에서 C키를 연속으로 입력하면 자동으로 가져오기 실행")
        self.auto_import_checkbox.stateChanged.connect(self.on_auto_import_toggled)
        self.auto_import_checkbox.setStyleSheet("font-size: 10px;")
        
        count_label = QLabel("연속:")
        count_label.setMinimumWidth(40)
        count_label.setToolTip("Ctrl+C를 몇 번 연속으로 입력해야 자동 가져오기가 실행될지 설정")
        count_label.setStyleSheet("font-size: 10px;")
        
        self.auto_import_count_spinbox = QSpinBox()
        self.auto_import_count_spinbox.setRange(1, 10)  # 1~10회
        self.auto_import_count_spinbox.setSuffix("회")
        self.auto_import_count_spinbox.setValue(1)  # 기본값 1회
        self.auto_import_count_spinbox.setMinimumWidth(70)
        self.auto_import_count_spinbox.setToolTip("Ctrl+C를 연속으로 입력할 횟수 (1~10회)")
        self.auto_import_count_spinbox.valueChanged.connect(self.on_auto_import_count_changed)
        self.auto_import_count_spinbox.setEnabled(False)  # 초기에는 비활성화
        self.auto_import_count_spinbox.setStyleSheet("font-size: 10px;")
        
        auto_import_layout.addWidget(self.auto_import_checkbox)
        auto_import_layout.addWidget(count_label)
        auto_import_layout.addWidget(self.auto_import_count_spinbox)

        # 완료 후 메모리 옵션
        memory_label = QLabel("완료 후:")
        memory_label.setMinimumWidth(50)
        memory_label.setToolTip("붙여넣기 완료 후 데이터 처리 방식")
        memory_label.setStyleSheet("font-size: 10px;")

        self.memory_group = QButtonGroup()

        self.memory_keep_radio = QRadioButton("유지")
        self.memory_keep_radio.setChecked(True)
        self.memory_keep_radio.setToolTip("붙여넣기 완료 후 데이터 유지 (다시 사용 가능)")
        self.memory_keep_radio.setStyleSheet("font-size: 10px;")

        self.memory_clear_radio = QRadioButton("비우기")
        self.memory_clear_radio.setToolTip("붙여넣기 완료 후 데이터 자동 삭제")
        self.memory_clear_radio.setStyleSheet("font-size: 10px;")

        self.memory_group.addButton(self.memory_keep_radio, 0)
        self.memory_group.addButton(self.memory_clear_radio, 1)

        auto_import_layout.addWidget(memory_label)
        auto_import_layout.addWidget(self.memory_keep_radio)
        auto_import_layout.addWidget(self.memory_clear_radio)
        auto_import_layout.addStretch()
        
        # 다섯 번째 행: 데이터 가공 버튼들
        transform_layout = QHBoxLayout()

        transform_label = QLabel("데이터 가공:")
        transform_label.setMinimumWidth(60)
        transform_label.setStyleSheet("font-size: 10px;")

        # 세로반전 버튼 (열 순서 반전)
        self.vertical_reverse_button = QPushButton("세로반전")
        self.vertical_reverse_button.setMinimumHeight(35)
        self.vertical_reverse_button.setMinimumWidth(90)
        self.vertical_reverse_button.setToolTip("열(컬럼) 순서를 반전합니다 (첫 번째 열 ↔ 마지막 열)")
        self.vertical_reverse_button.clicked.connect(self.reverse_horizontal_data)  # 세로반전 버튼 → 가로반전 동작
        self.vertical_reverse_button.setEnabled(False)  # 초기에는 비활성화
        self.vertical_reverse_button.setStyleSheet("font-size: 9px;")

        # 가로반전 버튼 (행 순서 반전)
        self.horizontal_reverse_button = QPushButton("가로반전")
        self.horizontal_reverse_button.setMinimumHeight(35)
        self.horizontal_reverse_button.setMinimumWidth(90)
        self.horizontal_reverse_button.setToolTip("행(row) 순서를 반전합니다 (첫 번째 행 ↔ 마지막 행)")
        self.horizontal_reverse_button.clicked.connect(self.reverse_vertical_data)  # 가로반전 버튼 → 세로반전 동작
        self.horizontal_reverse_button.setEnabled(False)  # 초기에는 비활성화
        self.horizontal_reverse_button.setStyleSheet("font-size: 9px;")

        # 중복삭제 버튼
        self.remove_duplicates_button = QPushButton("중복삭제")
        self.remove_duplicates_button.setMinimumHeight(35)
        self.remove_duplicates_button.setMinimumWidth(90)
        self.remove_duplicates_button.setToolTip("중복된 행을 삭제하고 고유값만 남깁니다 (전체 선택 모드)")
        self.remove_duplicates_button.clicked.connect(self.remove_duplicates_data)
        self.remove_duplicates_button.setEnabled(False)  # 초기에는 비활성화
        self.remove_duplicates_button.setStyleSheet("font-size: 9px;")

        transform_layout.addWidget(transform_label)
        transform_layout.addWidget(self.vertical_reverse_button)
        transform_layout.addWidget(self.horizontal_reverse_button)
        transform_layout.addWidget(self.remove_duplicates_button)
        transform_layout.addStretch()

        # 여섯 번째 행: 여러 행/열 삭제 기능
        delete_layout = QHBoxLayout()

        delete_label = QLabel("행/열 삭제:")
        delete_label.setMinimumWidth(60)
        delete_label.setStyleSheet("font-size: 10px;")

        # 행 삭제 텍스트박스와 버튼
        row_delete_label = QLabel("행:")
        row_delete_label.setMinimumWidth(20)
        row_delete_label.setStyleSheet("font-size: 10px;")

        self.row_delete_textbox = QLineEdit()
        self.row_delete_textbox.setPlaceholderText("1,3,5")
        self.row_delete_textbox.setMinimumWidth(80)
        self.row_delete_textbox.setMaximumWidth(120)
        self.row_delete_textbox.setToolTip("삭제할 행 번호를 콤마로 구분하여 입력 (예: 1,3,5)")
        self.row_delete_textbox.setStyleSheet("font-size: 10px;")

        self.row_delete_button = QPushButton("행삭제")
        self.row_delete_button.setMinimumHeight(35)
        self.row_delete_button.setMinimumWidth(60)
        self.row_delete_button.setToolTip("입력된 행들을 삭제합니다")
        self.row_delete_button.clicked.connect(self.delete_multiple_rows)
        self.row_delete_button.setEnabled(False)
        self.row_delete_button.setStyleSheet("font-size: 9px;")

        # 열 삭제 텍스트박스와 버튼
        col_delete_label = QLabel("열:")
        col_delete_label.setMinimumWidth(20)
        col_delete_label.setStyleSheet("font-size: 10px;")

        self.col_delete_textbox = QLineEdit()
        self.col_delete_textbox.setPlaceholderText("1,3,5")
        self.col_delete_textbox.setMinimumWidth(80)
        self.col_delete_textbox.setMaximumWidth(120)
        self.col_delete_textbox.setToolTip("삭제할 열 번호를 콤마로 구분하여 입력 (예: 1,3,5)")
        self.col_delete_textbox.setStyleSheet("font-size: 10px;")

        self.col_delete_button = QPushButton("열삭제")
        self.col_delete_button.setMinimumHeight(35)
        self.col_delete_button.setMinimumWidth(60)
        self.col_delete_button.setToolTip("입력된 열들을 삭제합니다")
        self.col_delete_button.clicked.connect(self.delete_multiple_cols)
        self.col_delete_button.setEnabled(False)
        self.col_delete_button.setStyleSheet("font-size: 9px;")

        delete_layout.addWidget(delete_label)
        delete_layout.addWidget(row_delete_label)
        delete_layout.addWidget(self.row_delete_textbox)
        delete_layout.addWidget(self.row_delete_button)
        delete_layout.addWidget(col_delete_label)
        delete_layout.addWidget(self.col_delete_textbox)
        delete_layout.addWidget(self.col_delete_button)
        delete_layout.addStretch()
        
        # 메인 레이아웃에 추가
        settings_main_layout.addLayout(direction_layout)
        settings_main_layout.addLayout(action_layout)
        settings_main_layout.addLayout(delay_layout)
        settings_main_layout.addLayout(auto_import_layout)
        settings_main_layout.addLayout(transform_layout)
        settings_main_layout.addLayout(delete_layout)
        
        parent_layout.addWidget(settings_group)
    
    def create_data_area(self, parent_layout):
        """데이터 그리드 영역 생성"""
        # 데이터 그리드 위젯
        self.data_grid = DataGridWidget(self)
        self.data_grid.data_changed.connect(self.on_data_grid_changed)
        
        # 스플리터로 크기 조절 가능하게
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(self.data_grid)
        splitter.setSizes([400])  # 기본 크기
        
        parent_layout.addWidget(splitter, 1)  # stretch factor 1
    
    
    def create_status_bar(self):
        """상태바 생성"""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        
        self.status_bar.showMessage("CTRL_V_Viva가 시작되었습니다. 클립보드에서 데이터를 가져와주세요.")
    
    def setup_connections(self):
        """시그널-슬롯 연결 설정"""
        # 방향 변경 감지
        self.direction_group.idToggled.connect(self.on_direction_changed)
        
        # 데이터 그리드 연결
        self.data_grid.cell_clicked.connect(self.on_cell_clicked)
        
        # 내부 시그널 연결
        self.data_loaded.connect(self.on_data_loaded)
        
        # 키보드 훅 및 붙여넣기 컨트롤러 연결
        self.setup_paste_system()
    
    def setup_paste_system(self):
        """붙여넣기 시스템 설정 및 연결"""
        try:
            # 키보드 매니저 시그널 연결
            self.keyboard_manager.paste_requested.connect(self.on_paste_requested)
            self.keyboard_manager.auto_import_requested.connect(self.on_auto_import_requested)
            self.keyboard_manager.manager_started.connect(self.on_keyboard_hook_started)
            self.keyboard_manager.manager_stopped.connect(self.on_keyboard_hook_stopped)
            
            # 붙여넣기 컨트롤러 시그널 연결
            self.paste_controller.paste_completed.connect(self.on_paste_completed)
            self.paste_controller.paste_failed.connect(self.on_paste_failed)
            self.paste_controller.sequence_completed.connect(self.on_sequence_completed)
            self.paste_controller.position_changed.connect(self.on_paste_position_changed)
            self.paste_controller.status_changed.connect(self.on_paste_status_changed)
            self.paste_controller.memory_clear_ready.connect(self.on_memory_clear_ready)
            
            # 초기 설정값 적용 (UI에서 설정된 값 사용)
            delay_ms = self.delay_spinbox.value()
            self.keyboard_manager.set_delay(delay_ms)
            
            # 붙여넣기 후 동작 설정 적용 (라디오 버튼에서 현재 선택된 값 사용)
            if self.after_paste_none.isChecked():
                action = AfterPasteAction.NONE
            elif self.after_paste_tab.isChecked():
                action = AfterPasteAction.TAB
            elif self.after_paste_space.isChecked():
                action = AfterPasteAction.SPACE
            else:  # after_paste_enter.isChecked() or default
                action = AfterPasteAction.ENTER
                
            self.paste_controller.set_after_paste_action(action)
            print(f"[PASTE_SYSTEM] 붙여넣기 후 동작 초기 설정: {action}")
            
            # 붙여넣기 후 동작 딜레이 설정 적용
            after_paste_delay_ms = self.after_paste_delay_spinbox.value()
            self.paste_controller.set_after_paste_delay(after_paste_delay_ms)
            
            # 키보드 훅 시작
            self.keyboard_manager.start(delay_ms)
            
        except Exception as e:
            print(f"붙여넣기 시스템 설정 오류: {e}")
    
    def load_settings(self):
        """설정 파일에서 윈도우 설정 로드"""
        try:
            # 윈도우 위치 및 크기
            window_settings = self.config_manager.get_window_settings()
            
            pos = window_settings["position"]
            size = window_settings["size"]
            
            self.move(pos["x"], pos["y"])
            self.resize(size["width"], size["height"])
            
            # 붙여넣기 방향 설정
            direction = self.config_manager.get("paste_settings.direction", "horizontal")
            if direction == "horizontal":
                self.horizontal_radio.setChecked(True)
            else:
                self.vertical_radio.setChecked(True)
                
            self.paste_direction = direction
            
            # 붙여넣기 후 동작 설정 로드
            after_paste_action = self.config_manager.get("paste_settings.after_paste_action", "enter")
            if after_paste_action == "none":
                self.after_paste_none.setChecked(True)
            elif after_paste_action == "tab":
                self.after_paste_tab.setChecked(True)
            elif after_paste_action == "space":
                self.after_paste_space.setChecked(True)
            else:  # enter or default
                self.after_paste_enter.setChecked(True)
            
            # 딜레이 설정 로드 (config.json 저장된 값 우선 사용)
            delay_ms = self.config_manager.get("paste_settings.duplicate_prevention_delay", 10)
            self.delay_spinbox.setValue(delay_ms)
            print(f"[SETTINGS] config.json에서 중복 방지 딜레이 로드: {delay_ms}ms")
            
            # 붙여넣기 후 동작 딜레이 설정 로드
            after_paste_delay_ms = self.config_manager.get("paste_settings.after_paste_delay", 10)
            self.after_paste_delay_spinbox.setValue(after_paste_delay_ms)
            print(f"[SETTINGS] config.json에서 붙여넣기 후 딜레이 로드: {after_paste_delay_ms}ms")
            
            # 자동 가져오기 설정 로드
            auto_import_enabled = self.config_manager.get("auto_import_settings.enabled", False)
            auto_import_count = self.config_manager.get("auto_import_settings.count", 1)
            
            self.auto_import_checkbox.setChecked(auto_import_enabled)
            self.auto_import_count_spinbox.setValue(auto_import_count)
            self.auto_import_count_spinbox.setEnabled(auto_import_enabled)
            
            # 키보드 매니저에 설정 적용
            self.keyboard_manager.set_auto_import_enabled(auto_import_enabled)
            self.keyboard_manager.set_auto_import_count(auto_import_count)

            print(f"[SETTINGS] 자동 가져오기 설정 로드: 활성화={auto_import_enabled}, 횟수={auto_import_count}")

            # 행/열 삭제 설정 로드
            delete_settings = self.config_manager.get_delete_settings()
            self.row_delete_textbox.setText(delete_settings["row_delete_indices"])
            self.col_delete_textbox.setText(delete_settings["col_delete_indices"])

            print(f"[SETTINGS] 설정 로드 완료 - 방향: {direction}, 동작: {after_paste_action}, 중복방지: {delay_ms}ms, 동작딜레이: {after_paste_delay_ms}ms, 자동가져오기: {auto_import_enabled}({auto_import_count}회)")
            
        except Exception as e:
            print(f"설정 로드 오류: {e}")
    
    def save_settings(self):
        """현재 윈도우 설정을 파일에 저장"""
        try:
            # 윈도우 위치 및 크기 저장
            pos = self.pos()
            size = self.size()
            
            self.config_manager.set("misc_settings.window_position.x", pos.x())
            self.config_manager.set("misc_settings.window_position.y", pos.y())
            self.config_manager.set("misc_settings.window_size.width", size.width())
            self.config_manager.set("misc_settings.window_size.height", size.height())
            
            # 붙여넣기 방향 저장
            self.config_manager.set("paste_settings.direction", self.paste_direction)
            
            # 붙여넣기 후 동작 설정 저장
            if self.after_paste_none.isChecked():
                after_action_value = "none"
            elif self.after_paste_tab.isChecked():
                after_action_value = "tab"
            elif self.after_paste_space.isChecked():
                after_action_value = "space"
            else:  # after_paste_enter.isChecked() or default
                after_action_value = "enter"
            self.config_manager.set("paste_settings.after_paste_action", after_action_value)
            
            # 딜레이 설정 저장
            current_delay = self.delay_spinbox.value()
            self.config_manager.set("paste_settings.duplicate_prevention_delay", current_delay)
            
            # 붙여넣기 후 동작 딜레이 설정 저장
            current_after_paste_delay = self.after_paste_delay_spinbox.value()
            self.config_manager.set("paste_settings.after_paste_delay", current_after_paste_delay)
            
            # 자동 가져오기 설정 저장
            auto_import_enabled = self.auto_import_checkbox.isChecked()
            auto_import_count = self.auto_import_count_spinbox.value()
            
            self.config_manager.set("auto_import_settings.enabled", auto_import_enabled)
            self.config_manager.set("auto_import_settings.count", auto_import_count)

            # 행/열 삭제 설정 저장
            row_delete_text = self.row_delete_textbox.text().strip()
            col_delete_text = self.col_delete_textbox.text().strip()
            self.config_manager.set("delete_settings.row_delete_indices", row_delete_text)
            self.config_manager.set("delete_settings.col_delete_indices", col_delete_text)

            self.config_manager.save_config()
            print(f"[SETTINGS] 현재 설정 저장 완료 - 방향: {self.paste_direction}, 동작: {after_action_value}, 딜레이: {current_delay}ms, 동작딜레이: {current_after_paste_delay}ms, 자동가져오기: {auto_import_enabled}({auto_import_count}회)")
            
        except Exception as e:
            print(f"설정 저장 오류: {e}")
    
    @pyqtSlot()
    def load_clipboard_data(self):
        """클립보드에서 데이터 가져오기"""
        try:
            log_info("Starting clipboard data import...", "CLIPBOARD")

            # 새 데이터 가져오기 전 bulk_mode 리셋 (순차 모드로 초기화)
            if self.paste_controller.bulk_mode:
                print("[LOAD_DATA] 새 데이터 로드 - bulk_mode 리셋")
                self.paste_controller.set_bulk_mode(False)

            # 클립보드 데이터 가져오기
            log_debug("Getting clipboard data from ClipboardManager", "CLIPBOARD")
            if not self.clipboard_manager.get_clipboard_data():
                log_error("No data found in clipboard", "CLIPBOARD")
                self.status_bar.showMessage("클립보드에 데이터가 없습니다. 엑셀에서 데이터를 복사해주세요.")
                return False
            
            log_info("Clipboard data retrieved successfully", "CLIPBOARD")
            
            # 데이터 유효성 검사
            clipboard_text = ""
            try:
                import pyperclip
                clipboard_text = pyperclip.paste()
                log_debug(f"Clipboard content length: {len(clipboard_text) if clipboard_text else 0}", "CLIPBOARD")
            except Exception as e:
                log_error("Failed to access clipboard via pyperclip", "CLIPBOARD", e)
                pass
            
            log_debug("Validating clipboard data...", "CLIPBOARD")
            is_valid, message, analysis = self.data_validator.validate_clipboard_data(clipboard_text)
            
            if not is_valid:
                log_error(f"Data validation failed: {message}", "CLIPBOARD")
                QMessageBox.warning(self, "데이터 오류", f"데이터를 가져올 수 없습니다.\n\n{message}")
                return False
            
            log_info(f"Data validation passed: {analysis}", "CLIPBOARD")
            
            # 데이터 형식에 따른 자동 방향 설정
            data_info = self.clipboard_manager.get_data_info()
            log_debug(f"Auto-detecting paste direction: {data_info['rows']}x{data_info['columns']}", "CLIPBOARD")
            
            # 행이 많으면 세로 우선, 열이 많으면 가로 우선
            if data_info['rows'] > data_info['columns']:
                # 행 데이터 - 세로 우선
                suggested_direction = "vertical"
            elif data_info['columns'] > data_info['rows']:
                # 열 데이터 - 가로 우선  
                suggested_direction = "horizontal"
            else:
                # 행열 동일하거나 단일 - 기본값 유지 (가로 우선)
                suggested_direction = "horizontal"
            
            # 자동 설정된 방향 적용
            if suggested_direction != self.paste_direction:
                log_info(f"Auto-setting paste direction: {self.paste_direction} -> {suggested_direction}", "CLIPBOARD")
                self.paste_direction = suggested_direction
                
                # UI 라디오 버튼 업데이트
                if suggested_direction == "horizontal":
                    self.horizontal_radio.setChecked(True)
                else:
                    self.vertical_radio.setChecked(True)
            
            # 데이터 그리드에 표시
            log_debug("Displaying data in grid...", "CLIPBOARD")
            self.display_data()
            
            # 순차 데이터 준비
            log_debug("Preparing sequential data...", "CLIPBOARD")
            self.prepare_sequential_data()
            
            # 상태 업데이트
            log_debug("Updating UI state...", "CLIPBOARD")
            self.is_data_loaded = True
            self.data_loaded.emit(True)

            # 자동으로 1행1열에서 순차 붙여넣기 시작 (is_data_loaded = True 이후)
            log_debug("Starting auto paste at first cell...", "CLIPBOARD")
            self.auto_start_paste_at_first_cell()
            print(f"[LOAD_CLIPBOARD] 자동으로 1행1열에서 순차 붙여넣기 시작")

            # 성공 메시지
            data_info = self.clipboard_manager.get_data_info()
            log_info(f"Data import completed successfully: {data_info['rows']}x{data_info['columns']}, {len(self.sequential_data)} items", "CLIPBOARD")

            self.status_bar.showMessage(
                f"데이터 로드 완료: {data_info['rows']}행 x {data_info['columns']}열"
            )

            # QMessageBox.information 제거 - 상태바 메시지만 표시
            return True
            
        except Exception as e:
            log_error("Clipboard data import failed", "CLIPBOARD", e)
            QMessageBox.critical(self, "오류", f"데이터를 가져오는 중 오류가 발생했습니다.\n\n{str(e)}")
            return False
    
    def display_data(self):
        """데이터 그리드에 데이터 표시"""
        try:
            data_info = self.clipboard_manager.get_data_info()
            
            if data_info["has_data"]:
                self.data_grid.set_data(
                    headers=data_info["headers"],
                    rows=self.clipboard_manager.rows
                )
                
                # 현재 위치 초기화
                self.current_paste_position = {"row": 0, "col": 0}
                self.paste_index = 0
                
                # 첫 번째 셀을 현재 위치로 표시
                self.data_grid.set_current_position(0, 0)

                # 클립보드 설정은 start_sequence()에서 한 번만 수행 (중복 제거)
                # 여기서 설정하면 start_sequence()와 중복되어 타이밍 이슈 발생

                # 붙여넣기 컨트롤러에 데이터 설정
                direction = PasteDirection.HORIZONTAL if self.paste_direction == "horizontal" else PasteDirection.VERTICAL
                self.paste_controller.set_data(
                    grid_data=self.clipboard_manager.rows,
                    headers=data_info["headers"],
                    direction=direction,
                    start_row=0,
                    start_col=0
                )
                
                # 붙여넣기 후 동작 설정 (라디오 버튼에서 현재 선택된 값 사용)
                if self.after_paste_none.isChecked():
                    after_action = AfterPasteAction.NONE
                    action_text = "없음"
                elif self.after_paste_tab.isChecked():
                    after_action = AfterPasteAction.TAB
                    action_text = "Tab 키"
                elif self.after_paste_space.isChecked():
                    after_action = AfterPasteAction.SPACE
                    action_text = "Space 키"
                else:  # after_paste_enter.isChecked() or default
                    after_action = AfterPasteAction.ENTER
                    action_text = "Enter 키"
                    
                self.paste_controller.set_after_paste_action(after_action)
                print(f"[DISPLAY_DATA] 붙여넣기 후 동작 설정 완료: {action_text}")
                
                # auto_start_paste_at_first_cell()는 load_clipboard_data()에서 호출됨
                
        except Exception as e:
            print(f"데이터 표시 오류: {e}")
    
    def prepare_sequential_data(self):
        """순차적 붙여넣기를 위한 데이터 준비"""
        try:
            # 중요: 붙여넣기 진행 중이면 현재 위치 보존
            preserved_position = {"row": self.current_paste_position["row"], "col": self.current_paste_position["col"]}

            # 붙여넣기 컨트롤러가 활성 상태면 실제 진행 위치 감지
            if (hasattr(self, 'paste_controller') and self.paste_controller and
                self.paste_controller.is_active and self.paste_controller.current_index > 0):
                try:
                    # 현재 완료된 위치 계산 (마지막으로 완료된 위치)
                    completed_index = self.paste_controller.current_index - 1
                    completed_pos = self.paste_controller._get_position_from_index(completed_index)
                    preserved_position["row"] = completed_pos[0]
                    preserved_position["col"] = completed_pos[1]
                    print(f"[PREPARE_DATA] 붙여넣기 진행 중 - 현재 위치 보존: ({preserved_position['row']}, {preserved_position['col']})")
                except Exception as e:
                    print(f"[PREPARE_DATA] 현재 위치 감지 실패, 기본값 사용: {e}")

            # 보존된 위치로 current_paste_position 업데이트
            self.current_paste_position = preserved_position

            # data_grid의 방향 설정 동기화
            self.data_grid.set_paste_direction(self.paste_direction)

            self.sequential_data = self.clipboard_manager.get_sequential_data(
                direction=self.paste_direction,
                start_row=self.current_paste_position["row"],
                start_col=self.current_paste_position["col"]
            )

            self.paste_index = 0

            # paste_controller 데이터도 업데이트 (삭제된 데이터 반영)
            # 단, 이미 시작된 상태면 set_data 호출하지 않음 (클립보드 데이터 덮어쓰기 방지)
            if hasattr(self, 'paste_controller') and self.paste_controller:
                # 이미 활성화되어 있으면 건너뛰기
                if self.paste_controller.is_active:
                    print(f"[PREPARE_DATA] 붙여넣기 컨트롤러 이미 활성 - set_data 건너뜀")
                else:
                    from core.paste_controller import PasteDirection
                    controller_direction = PasteDirection.HORIZONTAL if self.paste_direction == "horizontal" else PasteDirection.VERTICAL

                    # 중요: 실제 그리드 데이터로 paste_controller 업데이트 (완전 동기화)
                    if hasattr(self.data_grid, 'data_rows') and hasattr(self.data_grid, 'headers'):
                        print(f"[PREPARE_DATA] 실제 그리드 데이터를 컨트롤러에 설정: {len(self.data_grid.data_rows)}x{len(self.data_grid.data_rows[0]) if self.data_grid.data_rows else 0}")
                        print(f"[PREPARE_DATA] 보존된 시작 위치 사용: ({self.current_paste_position['row']}, {self.current_paste_position['col']})")
                        self.paste_controller.set_data(
                            grid_data=self.data_grid.data_rows,
                            headers=self.data_grid.headers,
                            direction=controller_direction,
                            start_row=self.current_paste_position["row"],
                            start_col=self.current_paste_position["col"]
                        )
                        print(f"[DATA_UPDATE] paste_controller 데이터 업데이트 완료: {len(self.data_grid.data_rows)}행 x {len(self.data_grid.headers)}열")

        except Exception as e:
            print(f"순차 데이터 준비 오류: {e}")
            self.sequential_data = []
    
    @pyqtSlot()
    def clear_clipboard(self):
        """클립보드 및 데이터 비우기"""
        try:
            log_info("Clearing clipboard and data...", "CLIPBOARD")
            
            # 클립보드 비우기
            if self.clipboard_manager.clear_clipboard():
                log_info("Clipboard cleared successfully", "CLIPBOARD")
                
                # 데이터 그리드 비우기
                self.data_grid.clear_data()
                
                # 상태 초기화
                self.is_data_loaded = False
                self.current_paste_position = {"row": 0, "col": 0}
                self.sequential_data = []
                
                # 데이터 가공 버튼들 비활성화
                self.vertical_reverse_button.setEnabled(False)
                self.horizontal_reverse_button.setEnabled(False)
                self.row_delete_button.setEnabled(False)
                self.col_delete_button.setEnabled(False)
                
                # 붙여넣기 컨트롤러 초기화
                self.paste_controller.reset()
                
                self.status_bar.showMessage("클립보드와 데이터가 비워졌습니다.")
                log_info("All data cleared successfully", "CLIPBOARD")
            else:
                log_error("Failed to clear clipboard", "CLIPBOARD")
                self.status_bar.showMessage("클립보드를 비우는데 실패했습니다.")
                
        except Exception as e:
            log_error("Error clearing clipboard and data", "CLIPBOARD", e)
            self.status_bar.showMessage(f"오류: {str(e)}")
    
    @pyqtSlot()
    def reverse_vertical_data(self):
        """세로반전 버튼 클릭 시 처리 - 열 순서 반전"""
        try:
            log_info("Starting vertical data reversal (column order)", "TRANSFORM")
            
            if not self.is_data_loaded:
                self.status_bar.showMessage("데이터가 로드되지 않았습니다.")
                return
            
            # ClipboardManager의 세로반전 실행
            if self.clipboard_manager.reverse_vertical():
                # 그리드 업데이트
                self.display_data()

                # 순차 데이터 재준비 및 paste_controller 동기화
                self.prepare_sequential_data()

                # 현재 선택된 셀에서 순차 붙여넣기 시작
                self.auto_start_paste_at_current_cell()
                
                self.status_bar.showMessage("✅ 세로반전 완료: 열(컬럼) 순서가 반전되었습니다")
                log_info("Vertical data reversal completed successfully", "TRANSFORM")
                
                # 확인창 제거 - 상태바 메시지만 표시
            else:
                self.status_bar.showMessage("❌ 세로반전 실패")
                log_error("Vertical data reversal failed", "TRANSFORM")
                
        except Exception as e:
            log_error("Error during vertical data reversal", "TRANSFORM", e)
            self.status_bar.showMessage(f"세로반전 오류: {str(e)}")
            QMessageBox.critical(self, "오류", f"세로반전 중 오류가 발생했습니다:\n{str(e)}")
    
    @pyqtSlot()
    def reverse_horizontal_data(self):
        """가로반전 버튼 클릭 시 처리 - 행 순서 반전"""
        try:
            log_info("Starting horizontal data reversal (row order)", "TRANSFORM")
            
            if not self.is_data_loaded:
                self.status_bar.showMessage("데이터가 로드되지 않았습니다.")
                return
            
            # ClipboardManager의 가로반전 실행
            if self.clipboard_manager.reverse_horizontal():
                # 그리드 업데이트
                self.display_data()

                # 순차 데이터 재준비 및 paste_controller 동기화
                self.prepare_sequential_data()

                # 현재 선택된 셀에서 순차 붙여넣기 시작
                self.auto_start_paste_at_current_cell()
                
                self.status_bar.showMessage("✅ 가로반전 완료: 행(row) 순서가 반전되었습니다")
                log_info("Horizontal data reversal completed successfully", "TRANSFORM")
                
                # 확인창 제거 - 상태바 메시지만 표시
            else:
                self.status_bar.showMessage("❌ 가로반전 실패")
                log_error("Horizontal data reversal failed", "TRANSFORM")
                
        except Exception as e:
            log_error("Error during horizontal data reversal", "TRANSFORM", e)
            self.status_bar.showMessage(f"가로반전 오류: {str(e)}")
            QMessageBox.critical(self, "오류", f"가로반전 중 오류가 발생했습니다:\n{str(e)}")

    def remove_duplicates_data(self):
        """중복삭제 버튼 클릭 시 처리 - 고유값만 남기고 전체 선택 모드"""
        try:
            log_info("Starting duplicate removal", "TRANSFORM")

            if not self.is_data_loaded:
                self.status_bar.showMessage("데이터가 로드되지 않았습니다.")
                return

            # ClipboardManager의 중복 제거 실행
            success, removed_count, unique_count = self.clipboard_manager.remove_duplicates()

            if success:
                # 그리드 업데이트
                self.display_data()

                # 순차 데이터 재준비 및 paste_controller 동기화
                self.prepare_sequential_data()

                # 일괄 붙여넣기 모드 활성화
                self.paste_controller.set_bulk_mode(True)

                # 그리드에서 전체 셀 선택 표시
                self.data_grid.select_all_cells()

                self.status_bar.showMessage(f"중복 {removed_count}개 제거, {unique_count}개 고유값 (전체 선택 - Ctrl+V로 일괄 붙여넣기)")
                log_info(f"Duplicate removal completed: {removed_count} removed, {unique_count} unique", "TRANSFORM")

            else:
                self.status_bar.showMessage("중복삭제 실패")
                log_error("Duplicate removal failed", "TRANSFORM")

        except Exception as e:
            log_error("Error during duplicate removal", "TRANSFORM", e)
            self.status_bar.showMessage(f"중복삭제 오류: {str(e)}")
            QMessageBox.critical(self, "오류", f"중복삭제 중 오류가 발생했습니다:\n{str(e)}")

    def on_data_grid_changed(self):
        """데이터 그리드 변경 시 처리 - clipboard_manager 데이터 업데이트"""
        try:
            # 그리드의 현재 데이터를 clipboard_manager에 동기화
            if hasattr(self.data_grid, 'headers') and hasattr(self.data_grid, 'data_rows'):
                self.clipboard_manager.headers = self.data_grid.headers.copy()
                self.clipboard_manager.rows = [row.copy() for row in self.data_grid.data_rows]
                self.clipboard_manager.current_data = self.clipboard_manager.rows
                print(f"[DATA_SYNC] clipboard_manager 데이터 동기화: {len(self.clipboard_manager.rows)}행 x {len(self.clipboard_manager.headers)}열")
                
                # 순차 데이터 업데이트
                self.prepare_sequential_data()
                
        except Exception as e:
            print(f"데이터 동기화 오류: {e}")
    
    @pyqtSlot(int, bool)
    def on_direction_changed(self, button_id, checked):
        """방향 변경 시 처리"""
        if not checked:
            return

        old_direction = self.paste_direction

        if button_id == 0:  # 가로 (탭)
            self.paste_direction = "horizontal"
        elif button_id == 1:  # 세로 (엔터)
            self.paste_direction = "vertical"

        # 방향이 변경되었고 데이터가 로드되어 있으면 순차 데이터 재준비
        if old_direction != self.paste_direction and self.is_data_loaded:
            # 중요: 실제 그리드에서 현재 선택된 셀의 위치를 가져와서 클립보드 동기화
            # QTableWidget의 현재 선택된 셀 위치 가져오기
            current_row = self.current_paste_position["row"]
            current_col = self.current_paste_position["col"]

            try:
                # 중요: 붙여넣기 진행 중이면 paste_controller에서 현재 위치 가져오기
                if (hasattr(self, 'paste_controller') and self.paste_controller and
                    self.paste_controller.is_active and self.paste_controller.current_index > 0):
                    # 현재 완료된 위치 계산 (마지막으로 완료된 위치)
                    completed_index = self.paste_controller.current_index - 1
                    completed_pos = self.paste_controller._get_position_from_index(completed_index)
                    current_row = completed_pos[0]
                    current_col = completed_pos[1]
                    print(f"[DIRECTION_SYNC] 컨트롤러에서 완료된 위치 사용: ({current_row}, {current_col}) (인덱스: {completed_index})")
                # 그리드에서 실제 선택된 위치 감지
                elif hasattr(self.data_grid, 'table_widget') and self.data_grid.table_widget:
                    current_item = self.data_grid.table_widget.currentItem()
                    if current_item:
                        selected_row = current_item.row()
                        selected_col = current_item.column()
                        current_row = selected_row
                        current_col = selected_col
                        print(f"[DIRECTION_SYNC] 그리드에서 실제 선택된 셀: ({selected_row}, {selected_col})")
                    else:
                        print(f"[DIRECTION_SYNC] 그리드에서 선택된 셀 없음, 기본값 사용: ({current_row}, {current_col})")
                else:
                    print(f"[DIRECTION_SYNC] table_widget 없음, 기본값 사용: ({current_row}, {current_col})")
            except Exception as e:
                print(f"[DIRECTION_SYNC] 선택된 셀 위치 가져오기 실패: {e}, 기본값 사용")

            cell_data = ""
            # 중요: 실제 그리드 데이터를 우선 사용 (data_grid.data_rows)
            if (hasattr(self.data_grid, 'data_rows') and self.data_grid.data_rows and
                0 <= current_row < len(self.data_grid.data_rows) and
                0 <= current_col < len(self.data_grid.data_rows[current_row])):
                cell_data = str(self.data_grid.data_rows[current_row][current_col])
                print(f"[DIRECTION_SYNC] 실제 그리드 데이터 사용: '{cell_data}' at ({current_row}, {current_col})")
            # 백업: clipboard_manager 데이터 사용
            elif (self.clipboard_manager.rows and
                  0 <= current_row < len(self.clipboard_manager.rows) and
                  0 <= current_col < len(self.clipboard_manager.rows[current_row])):
                cell_data = str(self.clipboard_manager.rows[current_row][current_col])
                print(f"[DIRECTION_SYNC] 클립보드 매니저 데이터 사용: '{cell_data}' at ({current_row}, {current_col})")

            # 중요: current_paste_position 업데이트 (방향 변경 시 현재 위치 유지)
            self.current_paste_position = {"row": current_row, "col": current_col}
            print(f"[DIRECTION_SYNC] current_paste_position 업데이트: ({current_row}, {current_col})")

            print(f"[DIRECTION_SYNC] 방향 변경 시 실제 선택된 셀 데이터를 클립보드에 설정: '{cell_data}' at ({current_row}, {current_col})")
            if cell_data:
                try:
                    # paste_controller의 안전한 클립보드 설정 함수 사용 (EmptyClipboard 포함)
                    success = self.paste_controller._set_clipboard_single_data(str(cell_data))
                    if success:
                        print(f"[DIRECTION_SYNC] 클립보드 설정 성공 (모든 형식 제거됨): '{cell_data}'")
                    else:
                        print(f"[DIRECTION_SYNC] 클립보드 설정 실패")
                except Exception as e:
                    print(f"[DIRECTION_SYNC] 클립보드 설정 오류: {e}")

            # 붙여넣기 컨트롤러 방향 업데이트 (set_direction 메서드 사용)
            direction = PasteDirection.HORIZONTAL if self.paste_direction == "horizontal" else PasteDirection.VERTICAL
            self.paste_controller.set_direction(direction, regenerate=True)

            # 순차 데이터 재준비 (방향 설정 후)
            self.prepare_sequential_data()

            # 상태 메시지 업데이트
            current_index = self.paste_controller.current_index
            direction_text = '가로' if self.paste_direction == 'horizontal' else '세로'

            if self.paste_controller.is_active and current_index > 0:
                self.status_bar.showMessage(f"붙여넣기 방향이 {direction_text}로 변경되었습니다. (현재 위치에서 계속)")
            else:
                self.status_bar.showMessage(f"붙여넣기 방향이 {direction_text}로 변경되었습니다.")

            # 현재 선택된 셀 클릭 효과 발생 (좌표 지정 및 셀 선택)
            self.trigger_current_cell_click()
    
    @pyqtSlot(int, bool)
    def on_after_paste_changed(self, button_id, checked):
        """붙여넣기 후 동작 변경 시 처리"""
        if not checked:
            return
            
        try:
            # 버튼 ID를 기반으로 동작 결정
            if button_id == 0:  # 없음
                action = AfterPasteAction.NONE
                action_value = "none"
                action_text = "없음"
            elif button_id == 1:  # Tab
                action = AfterPasteAction.TAB
                action_value = "tab"
                action_text = "Tab 키"
            elif button_id == 2:  # Enter
                action = AfterPasteAction.ENTER
                action_value = "enter"
                action_text = "Enter 키"
            elif button_id == 3:  # Space
                action = AfterPasteAction.SPACE
                action_value = "space"
                action_text = "Space 키"
            else:
                action = AfterPasteAction.NONE
                action_value = "none"
                action_text = "없음"
            
            print(f"[SETTINGS] 붙여넣기 후 동작 변경: '{action_text}' (ID: {button_id})")
            
            # 붙여넣기 컨트롤러에 설정 즉시 적용
            self.paste_controller.set_after_paste_action(action)
            
            # config.json에 즉시 저장
            self.config_manager.set("paste_settings.after_paste_action", action_value)
            if self.config_manager.save_config():
                print(f"[SETTINGS] config.json에 붙여넣기 후 동작 저장 완료: {action_value}")
                self.status_bar.showMessage(f"붙여넣기 후 동작 설정 저장됨: {action_text}")
            else:
                print(f"[SETTINGS] config.json 저장 실패")
                self.status_bar.showMessage(f"붙여넣기 후 동작 설정 저장 실패: {action_text}")

            # bulk_mode일 때는 bulk 데이터 다시 준비 (구분자 변경 반영)
            # 순차 모드일 때만 셀 클릭 효과 발생
            if self.paste_controller.bulk_mode:
                print("[SETTINGS] 벌크 모드 - 구분자 변경으로 bulk 데이터 재준비")
                self.paste_controller._prepare_bulk_clipboard()
            else:
                # 현재 선택된 셀 클릭 효과 발생 (좌표 지정 및 셀 선택)
                self.trigger_current_cell_click()

        except Exception as e:
            print(f"붙여넣기 후 동작 설정 오류: {e}")
            self.status_bar.showMessage(f"붙여넣기 후 동작 설정 오류: {e}")
    
    @pyqtSlot(int)
    def on_delay_changed(self, delay_ms):
        """딜레이 설정 변경 시 처리 - 즉시 config.json 저장"""
        try:
            print(f"[SETTINGS] 딜레이 변경: {delay_ms}ms")
            
            # 키보드 매니저에 딜레이 설정
            self.keyboard_manager.set_delay(delay_ms)
            
            # config.json에 즉시 저장
            self.config_manager.set("paste_settings.duplicate_prevention_delay", delay_ms)
            if self.config_manager.save_config():
                print(f"[SETTINGS] config.json에 딜레이 저장 완료: {delay_ms}ms")
                self.status_bar.showMessage(f"딜레이 설정 저장됨: {delay_ms}ms")
            else:
                print(f"[SETTINGS] config.json 저장 실패")
                self.status_bar.showMessage(f"딜레이 설정 저장 실패: {delay_ms}ms")
            
        except Exception as e:
            print(f"딜레이 설정 오류: {e}")
            self.status_bar.showMessage(f"딜레이 설정 오류: {e}")
    
    def on_after_paste_delay_changed(self, delay_ms):
        """붙여넣기 후 동작 딜레이 설정 변경 시 처리 - 즉시 config.json 저장"""
        try:
            print(f"[SETTINGS] 붙여넣기 후 동작 딜레이 변경: {delay_ms}ms")
            
            # paste_controller에 딜레이 설정
            self.paste_controller.set_after_paste_delay(delay_ms)
            
            # config.json에 즉시 저장
            self.config_manager.set("paste_settings.after_paste_delay", delay_ms)
            if self.config_manager.save_config():
                print(f"[SETTINGS] config.json에 붙여넣기 후 딜레이 저장 완료: {delay_ms}ms")
                self.status_bar.showMessage(f"붙여넣기 후 딜레이 설정 저장됨: {delay_ms}ms")
            else:
                print(f"[SETTINGS] config.json 저장 실패")
                self.status_bar.showMessage(f"붙여넣기 후 딜레이 설정 저장 실패: {delay_ms}ms")
            
            # 현재 선택된 셀 클릭 효과 발생 (좌표 지정 및 셀 선택)
            self.trigger_current_cell_click()

        except Exception as e:
            print(f"붙여넣기 후 딜레이 설정 오류: {e}")
            self.status_bar.showMessage(f"붙여넣기 후 딜레이 설정 오류: {e}")
    
    def trigger_current_cell_click(self):
        """현재 선택된 셀을 다시 클릭하는 효과를 발생시킵니다"""
        try:
            if hasattr(self, 'data_grid') and self.data_grid and self.data_grid.current_position:
                current_row, current_col = self.data_grid.current_position
                print(f"[CELL_REFRESH] 현재 셀 클릭 효과 발생: ({current_row}, {current_col})")
                # 기존 on_cell_clicked 함수를 호출하여 셀 클릭 효과 실행
                self.on_cell_clicked(current_row, current_col)
            else:
                print(f"[CELL_REFRESH] 현재 선택된 셀이 없음 - 기본 위치 (0, 0) 사용")
                if hasattr(self, 'data_grid') and self.data_grid and len(self.data_grid.data_rows) > 0:
                    self.on_cell_clicked(0, 0)
        except Exception as e:
            print(f"[CELL_REFRESH] 셀 클릭 효과 발생 오류: {e}")

    @pyqtSlot(int, int)
    def on_cell_clicked(self, row, col):
        """그리드 셀 클릭 시 처리"""
        if not self.is_data_loaded:
            return
        
        try:
            # 셀 데이터 가져오기 (clipboard_manager에서 직접)
            cell_data = ""
            print(f"[CELL_CLICK] 클릭된 위치: ({row}, {col})")
            print(f"[CELL_CLICK] clipboard_manager.rows 크기: {len(self.clipboard_manager.rows) if self.clipboard_manager.rows else 'None'}")
            
            if self.clipboard_manager.rows and (0 <= row < len(self.clipboard_manager.rows)):
                print(f"[CELL_CLICK] {row}행 데이터: {self.clipboard_manager.rows[row]}")
                if (0 <= col < len(self.clipboard_manager.rows[row])):
                    cell_data = str(self.clipboard_manager.rows[row][col])
                    print(f"[CELL_CLICK] 셀 데이터 찾음: '{cell_data}'")
                else:
                    print(f"[CELL_CLICK] 열 인덱스 범위 초과: {col} >= {len(self.clipboard_manager.rows[row])}")
            else:
                print(f"[CELL_CLICK] 행 인덱스 범위 초과 또는 데이터 없음: {row}")
            
            print(f"[CELL_CLICK] 최종 셀 데이터: '{cell_data}'")
            print(f"[CELL_CLICK] 그리드 크기: {len(self.clipboard_manager.rows)}x{len(self.clipboard_manager.headers) if self.clipboard_manager.headers else 0}")
            print(f"[CELL_CLICK] data_grid 크기: {len(self.data_grid.data_rows) if hasattr(self.data_grid, 'data_rows') else 'N/A'}")
            
            # 중요: 클릭된 셀의 데이터를 바로 클립보드에 설정 (완전 동기화)
            print(f"[CELL_SYNC] 클릭된 셀 데이터를 클립보드에 직접 설정: '{cell_data}'")
            if cell_data:
                try:
                    # paste_controller의 안전한 클립보드 설정 함수 사용 (EmptyClipboard 포함)
                    success = self.paste_controller._set_clipboard_single_data(str(cell_data))
                    if success:
                        print(f"[CELL_SYNC] 클립보드 설정 성공 (모든 형식 제거됨): '{cell_data}'")
                    else:
                        print(f"[CELL_SYNC] 클립보드 설정 실패")
                except Exception as e:
                    print(f"[CELL_SYNC] 클립보드 설정 오류: {e}")

            # 일괄 모드였으면 순차 모드로 전환
            if self.paste_controller.bulk_mode:
                print("[CELL_CLICK] 일괄 모드 해제 -> 순차 모드로 전환")
                self.paste_controller.set_bulk_mode(False)

            # 클릭한 위치부터 다시 시작
            self.current_paste_position = {"row": row, "col": col}

            # 순차 데이터 재준비 (클릭한 위치부터)
            self.prepare_sequential_data()

            # 붙여넣기 컨트롤러도 업데이트
            direction = PasteDirection.HORIZONTAL if self.paste_direction == "horizontal" else PasteDirection.VERTICAL
            self.paste_controller.set_data(
                grid_data=self.clipboard_manager.rows,
                headers=self.clipboard_manager.headers,
                direction=direction,
                start_row=row,
                start_col=col
            )
            self.paste_controller.start_sequence()
            
            # 현재 위치 표시
            self.data_grid.set_current_position(row, col)
            
            
            # 클릭한 셀의 데이터와 함께 상태 메시지 표시 (메시지 박스 제거)
            self.status_bar.showMessage(
                f"시작 위치: {row+1}행 {col+1}열 (데이터: '{cell_data}') - "
                f"남은 항목: {len(self.sequential_data)}"
            )
            
            print(f"[CELL_CLICK_INFO] 클릭한 셀 정보 - 위치: {row+1}행 {col+1}열, 데이터: '{cell_data}'")
            
        except Exception as e:
            log_error("Error handling cell click", "UI", e)
            self.status_bar.showMessage(f"셀 클릭 처리 오류: {e}")
    
    @pyqtSlot(bool)
    def on_data_loaded(self, loaded):
        """데이터 로드 상태 변경 시 처리"""
        # 데이터 가공 버튼들 활성화/비활성화
        self.vertical_reverse_button.setEnabled(loaded)
        self.horizontal_reverse_button.setEnabled(loaded)
        self.remove_duplicates_button.setEnabled(loaded)
        self.row_delete_button.setEnabled(loaded)
        self.col_delete_button.setEnabled(loaded)

        if loaded:
            self.status_bar.showMessage("데이터가 로드되었습니다. 세로반전/가로반전/중복삭제/행열삭제 버튼을 사용할 수 있습니다.")
    
    
    @pyqtSlot()
    def on_paste_requested(self):
        """Ctrl+V 감지 시 처리 - 다음 데이터 붙여넣기"""
        try:
            print("[MAIN] on_paste_requested 메서드 호출됨")
            log_info("Paste requested by keyboard hook", "PASTE")

            # 일괄 붙여넣기 모드 체크
            if self.paste_controller.bulk_mode:
                print("[MAIN] 일괄 붙여넣기 모드 - 전체 데이터 한번에 붙여넣기")
                success = self.paste_controller.paste_bulk()
                if success:
                    log_info("Bulk paste operation successful", "PASTE")
                    self.status_bar.showMessage("일괄 붙여넣기 완료!")

                    # 그리드 전체 선택 해제
                    self.data_grid.deselect_all_cells()

                    # 메모리 비우기 옵션 체크 - 실제 붙여넣기 완료 후 지연 실행
                    if self.memory_clear_radio.isChecked():
                        # 벌크 붙여넣기는 데이터가 크므로 OS 붙여넣기 완료를 위해
                        # after_paste_delay + 100ms 추가 마진
                        delay_ms = self.after_paste_delay_spinbox.value() + 100
                        print(f"[BULK_PASTE] 메모리 비우기 {delay_ms}ms 후 실행 예약 (100ms 추가 마진)")
                        QTimer.singleShot(delay_ms, self.clear_clipboard)
                else:
                    log_error("Bulk paste operation failed", "PASTE")
                return

            # 순차 붙여넣기 모드
            remaining = self.paste_controller.get_remaining_count()
            log_debug(f"Data loaded: {self.is_data_loaded}, Remaining count: {remaining}", "PASTE")

            if self.is_data_loaded and remaining > 0:
                log_info(f"Attempting to paste next item ({remaining} remaining)", "PASTE")
                # 추가 디버깅 정보
                controller_status = self.paste_controller.get_status()
                print(f"[DEBUG] 컨트롤러 상태: active={controller_status.get('is_active')}, total={controller_status.get('total_items')}")

                success = self.paste_controller.paste_next()
                if success:
                    log_info("Paste operation successful", "PASTE")
                else:
                    log_error("Paste operation failed", "PASTE")
                    print("붙여넣기 실패 또는 완료됨")
            else:
                log_warning(f"No data to paste. Loaded: {self.is_data_loaded}, Remaining: {remaining}", "PASTE")
                print(f"[DEBUG] 붙여넣기할 데이터가 없습니다. 로드됨: {self.is_data_loaded}, 남은개수: {remaining}")
                # 컨트롤러 상태 확인
                if hasattr(self, 'paste_controller'):
                    controller_status = self.paste_controller.get_status()
                    print(f"[DEBUG] 컨트롤러 상태: {controller_status}")
                else:
                    print("[DEBUG] paste_controller가 없습니다")
        except Exception as e:
            log_error("Error processing paste request", "PASTE", e)
            print(f"붙여넣기 요청 처리 오류: {e}")
    
    @pyqtSlot()
    def on_keyboard_hook_started(self):
        """키보드 훅 시작됨"""
        self.status_bar.showMessage("키보드 후킹이 시작되었습니다.")
    
    @pyqtSlot()
    def on_keyboard_hook_stopped(self):
        """키보드 훅 중지됨"""
        self.status_bar.showMessage("키보드 후킹이 중지되었습니다.")
    
    @pyqtSlot(int, str)
    def on_paste_completed(self, index: int, data: str):
        """붙여넣기 완료 시 처리"""
        try:
            # 완료된 위치를 인덱스로부터 직접 계산
            row, col = self._get_position_from_index(index, self.paste_direction)

            print(f"[PASTE_COMPLETE] 완료 위치: ({row}, {col}), 인덱스: {index}, 데이터: '{data}'")

            # 완료된 셀을 완료로 표시
            self.data_grid.mark_cell_completed(row, col)
            print(f"[PASTE_COMPLETE] 셀 완료 표시 호출됨: ({row}, {col})")

            # 다음 위치는 data_grid에서 이미 처리되므로 여기서는 중복 처리하지 않음
            remaining = self.paste_controller.get_remaining_count()
            if remaining == 0:
                # 모든 완료 시에만 현재 위치 제거
                self.data_grid.set_current_position(-1, -1)
                print(f"[PASTE_COMPLETE] 모든 완료, 현재 위치 제거")

            log_info(f"Paste completed: [{index}] '{data}' at ({row}, {col}), remaining: {remaining}", "PASTE")

        except Exception as e:
            log_error("Error processing paste completion", "PASTE", e)
            print(f"붙여넣기 완료 처리 오류: {e}")
    
    def _get_position_from_index(self, index: int, direction: str):
        """인덱스로부터 row, col 위치 계산"""
        try:
            if not self.clipboard_manager.rows:
                return (0, 0)
                
            total_rows = len(self.clipboard_manager.rows)
            total_cols = len(self.clipboard_manager.headers)
            
            if direction == "horizontal":
                # 가로 방향: 행별로 진행
                row = index // total_cols
                col = index % total_cols
            else:  # vertical
                # 세로 방향: 열별로 진행
                col = index // total_rows
                row = index % total_rows
            
            print(f"[POSITION_CALC] 인덱스 {index} → 위치 ({row}, {col}) (방향: {direction})")
            return (row, col)
            
        except Exception as e:
            print(f"위치 계산 오류: {e}")
            return (0, 0)
    
    def _calculate_next_position(self, current_row: int, current_col: int, direction: str):
        """다음 붙여넣기 위치 계산"""
        try:
            if not self.clipboard_manager.rows:
                return None
                
            total_rows = len(self.clipboard_manager.rows)
            total_cols = len(self.clipboard_manager.headers)
            
            if direction == "horizontal":
                # 가로 방향: 열 먼저 증가, 끝에 도달하면 다음 행으로
                next_col = current_col + 1
                next_row = current_row
                
                if next_col >= total_cols:
                    next_col = 0
                    next_row = current_row + 1
                    
                if next_row >= total_rows:
                    return None  # 모든 데이터 완료
                    
            else:  # vertical
                # 세로 방향: 행 먼저 증가, 끝에 도달하면 다음 열로
                next_row = current_row + 1
                next_col = current_col
                
                if next_row >= total_rows:
                    next_row = 0
                    next_col = current_col + 1
                    
                if next_col >= total_cols:
                    return None  # 모든 데이터 완료
            
            return (next_row, next_col)
            
        except Exception as e:
            log_error("Error calculating next position", "PASTE", e)
            return None
    
    @pyqtSlot(int, str)
    def on_paste_failed(self, index: int, error_msg: str):
        """붙여넣기 실패 시 처리"""
        print(f"붙여넣기 실패: [{index}] {error_msg}")
        self.status_bar.showMessage(f"붙여넣기 실패: {error_msg}")
    
    @pyqtSlot()
    def on_sequence_completed(self):
        """모든 붙여넣기 완료 시 처리"""
        try:
            status = self.paste_controller.get_status()
            stats = status["statistics"]

            success_count = stats["successful_pastes"]
            total_count = stats["total_pastes"]

            completion_msg = f"순차 붙여넣기 완료! 성공: {success_count}/{total_count}"
            print(completion_msg)
            self.status_bar.showMessage(completion_msg)

            # 메모리 비우기는 on_memory_clear_ready에서 처리 (붙여넣기 후 동작 완료 후)
            print("[SEQUENCE_COMPLETE] 시퀀스 완료 - 메모리 비우기는 after_paste 동작 완료 후 처리됨")

        except Exception as e:
            print(f"완료 처리 오류: {e}")

    @pyqtSlot()
    def on_memory_clear_ready(self):
        """붙여넣기 후 동작 완료 후 메모리 비우기 처리"""
        try:
            if self.memory_clear_radio.isChecked():
                # OS 붙여넣기 완료를 위한 추가 지연 (100ms)
                # after_paste 동작 완료 후에도 OS가 실제 붙여넣기를 마칠 시간 필요
                print("[MEMORY_CLEAR] 메모리 비우기 옵션 활성화 - 100ms 후 데이터 초기화")
                QTimer.singleShot(100, self.clear_clipboard)
            else:
                print("[MEMORY_CLEAR] 메모리 유지 옵션 - 데이터 유지")
        except Exception as e:
            print(f"메모리 비우기 처리 오류: {e}")
    
    @pyqtSlot(int, int)
    def on_paste_position_changed(self, row: int, col: int):
        """붙여넣기 위치 변경 시 처리"""
        self.data_grid.set_current_position(row, col)
        self.current_paste_position = {"row": row, "col": col}
    
    @pyqtSlot(str)
    def on_paste_status_changed(self, status: str):
        """붙여넣기 상태 변경 시 처리"""
        # 상태바에 반영
        pass
    
    def on_auto_import_toggled(self, state):
        """자동 가져오기 체크박스 상태 변경 시 처리"""
        enabled = state == Qt.CheckState.Checked.value
        
        # 연속 횟수 설정 활성화/비활성화
        self.auto_import_count_spinbox.setEnabled(enabled)
        
        # 키보드 매니저에 설정 적용
        self.keyboard_manager.set_auto_import_enabled(enabled)
        
        if enabled:
            log_info(f"자동 가져오기 기능 활성화 (연속 {self.auto_import_count_spinbox.value()}회)", "UI")
            self.status_bar.showMessage(f"자동 가져오기 기능이 활성화되었습니다. (연속 {self.auto_import_count_spinbox.value()}회)")
        else:
            log_info("자동 가져오기 기능 비활성화", "UI")
            self.status_bar.showMessage("자동 가져오기 기능이 비활성화되었습니다.")
    
    def on_auto_import_count_changed(self, count):
        """자동 가져오기 연속 횟수 변경 시 처리"""
        # 키보드 매니저에 설정 적용
        self.keyboard_manager.set_auto_import_count(count)
        
        log_info(f"자동 가져오기 연속 횟수 변경: {count}회", "UI")
        if self.auto_import_checkbox.isChecked():
            self.status_bar.showMessage(f"자동 가져오기 연속 횟수가 {count}회로 설정되었습니다.")
    
    @pyqtSlot()
    def on_auto_import_requested(self):
        """자동 가져오기 요청 시 처리"""
        log_info("자동 가져오기 요청 감지", "UI")
        self.status_bar.showMessage("[AUTO] 자동 가져오기 실행 중...")

        # Excel이 클립보드 작업 완료 후 실행 (50ms 지연)
        # Ctrl+C 직후에는 Excel이 아직 클립보드를 잡고 있을 수 있음
        QTimer.singleShot(50, self._execute_auto_import)

    def _execute_auto_import(self):
        """자동 가져오기 실제 실행 (지연 후)"""
        # 가져오기 버튼 클릭과 동일한 동작 수행
        success = self.load_clipboard_data()

        if success:
            # 상태 메시지 업데이트 (잠시 후)
            QTimer.singleShot(500, lambda: self.status_bar.showMessage("자동 가져오기가 완료되었습니다."))
        else:
            # 실패 시 메시지
            QTimer.singleShot(500, lambda: self.status_bar.showMessage("자동 가져오기 실패 - 클립보드에 데이터가 없습니다."))

    @pyqtSlot()
    def delete_multiple_rows(self):
        """여러 행 삭제 처리"""
        try:
            if not self.is_data_loaded:
                self.status_bar.showMessage("데이터가 로드되지 않았습니다.")
                return

            # 텍스트박스에서 행 번호들 가져오기
            row_text = self.row_delete_textbox.text().strip()
            if not row_text:
                self.status_bar.showMessage("삭제할 행 번호를 입력해주세요.")
                return

            # 설정 저장
            self.config_manager.set("delete_settings.row_delete_indices", row_text)
            self.config_manager.save_config()

            # ClipboardManager로 행 삭제 수행
            if self.clipboard_manager.delete_multiple_rows(row_text):
                # 데이터 그리드 업데이트
                self.display_data()

                # 순차 데이터 재준비
                self.prepare_sequential_data()

                # 붙여넣기 컨트롤러 재시작 (중요!)
                if hasattr(self, 'paste_controller') and self.paste_controller:
                    from core.paste_controller import PasteDirection
                    controller_direction = PasteDirection.HORIZONTAL if self.paste_direction == "horizontal" else PasteDirection.VERTICAL

                    # 삭제 후 시작 위치 유효성 확인 및 조정
                    start_row = min(self.current_paste_position["row"], len(self.clipboard_manager.rows) - 1) if self.clipboard_manager.rows else 0
                    start_col = min(self.current_paste_position["col"], len(self.clipboard_manager.headers) - 1) if self.clipboard_manager.headers else 0
                    start_row = max(0, start_row)
                    start_col = max(0, start_col)

                    # 시작 위치 업데이트
                    self.current_paste_position = {"row": start_row, "col": start_col}

                # 현재 선택된 셀에서 순차 붙여넣기 시작
                self.auto_start_paste_at_current_cell()

                self.status_bar.showMessage(f"행 삭제 완료: {row_text} - 선택된 셀에서 순차붙여넣기 준비")
            else:
                self.status_bar.showMessage("행 삭제 실패")

        except Exception as e:
            print(f"행 삭제 오류: {e}")
            self.status_bar.showMessage(f"행 삭제 오류: {e}")

    @pyqtSlot()
    def delete_multiple_cols(self):
        """여러 열 삭제 처리"""
        try:
            if not self.is_data_loaded:
                self.status_bar.showMessage("데이터가 로드되지 않았습니다.")
                return

            # 텍스트박스에서 열 번호들 가져오기
            col_text = self.col_delete_textbox.text().strip()
            if not col_text:
                self.status_bar.showMessage("삭제할 열 번호를 입력해주세요.")
                return

            # 설정 저장
            self.config_manager.set("delete_settings.col_delete_indices", col_text)
            self.config_manager.save_config()

            # ClipboardManager로 열 삭제 수행
            if self.clipboard_manager.delete_multiple_cols(col_text):
                # 데이터 그리드 업데이트
                self.display_data()

                # 순차 데이터 재준비
                self.prepare_sequential_data()

                # 붙여넣기 컨트롤러 재시작 (중요!)
                if hasattr(self, 'paste_controller') and self.paste_controller:
                    from core.paste_controller import PasteDirection
                    controller_direction = PasteDirection.HORIZONTAL if self.paste_direction == "horizontal" else PasteDirection.VERTICAL

                    # 삭제 후 시작 위치 유효성 확인 및 조정
                    start_row = min(self.current_paste_position["row"], len(self.clipboard_manager.rows) - 1) if self.clipboard_manager.rows else 0
                    start_col = min(self.current_paste_position["col"], len(self.clipboard_manager.headers) - 1) if self.clipboard_manager.headers else 0
                    start_row = max(0, start_row)
                    start_col = max(0, start_col)

                    # 시작 위치 업데이트
                    self.current_paste_position = {"row": start_row, "col": start_col}

                # 현재 선택된 셀에서 순차 붙여넣기 시작
                self.auto_start_paste_at_current_cell()

                self.status_bar.showMessage(f"열 삭제 완료: {col_text} - 선택된 셀에서 순차붙여넣기 준비")
            else:
                self.status_bar.showMessage("열 삭제 실패")

        except Exception as e:
            print(f"열 삭제 오류: {e}")
            self.status_bar.showMessage(f"열 삭제 오류: {e}")

    def auto_start_paste_at_first_cell(self):
        """자동으로 1행1열(0,0)에서 순차 붙여넣기 시작"""
        try:
            if not self.is_data_loaded:
                print("[AUTO_START] 데이터가 로드되지 않음")
                return

            # 1행1열(0,0) 위치로 설정
            target_row = 0
            target_col = 0

            print(f"[AUTO_START] 자동으로 {target_row+1}행 {target_col+1}열에서 순차 붙여넣기 시작")

            # 현재 위치 업데이트
            self.current_paste_position = {"row": target_row, "col": target_col}

            # 데이터 그리드에서 해당 셀 선택 표시
            if hasattr(self, 'data_grid') and self.data_grid:
                self.data_grid.set_current_position(target_row, target_col)

            # 붙여넣기 컨트롤러 설정 및 시작 (prepare_sequential_data 제거)
            if hasattr(self, 'paste_controller') and self.paste_controller:
                from core.paste_controller import PasteDirection
                controller_direction = PasteDirection.HORIZONTAL if self.paste_direction == "horizontal" else PasteDirection.VERTICAL

                # 현재 그리드 데이터로 paste_controller 업데이트
                self.paste_controller.set_data(
                    grid_data=self.clipboard_manager.rows,
                    headers=self.clipboard_manager.headers,
                    direction=controller_direction,
                    start_row=target_row,
                    start_col=target_col
                )

                # 순차 붙여넣기 시작
                self.paste_controller.start_sequence()
                print(f"[AUTO_START] 붙여넣기 컨트롤러 시작됨 (시작위치: {target_row}, {target_col})")

            # 순차 데이터 준비 (paste_controller 설정 후)
            self.prepare_sequential_data()

        except Exception as e:
            print(f"자동 시작 오류: {e}")

    def auto_start_paste_at_current_cell(self):
        """현재 선택된 셀에서 순차 붙여넣기 시작"""
        try:
            if not self.is_data_loaded:
                print("[AUTO_START_CURRENT] 데이터가 로드되지 않음")
                return

            # 현재 선택된 셀 위치 가져오기
            if hasattr(self, 'data_grid') and self.data_grid:
                current_pos = self.data_grid.get_current_position()
                if current_pos:
                    target_row = current_pos[0]
                    target_col = current_pos[1]
                else:
                    # 현재 선택이 없으면 (0,0)을 기본값으로
                    target_row = 0
                    target_col = 0
            else:
                # 그리드가 없으면 (0,0)을 기본값으로
                target_row = 0
                target_col = 0

            print(f"[AUTO_START_CURRENT] 현재 선택된 셀 {target_row+1}행 {target_col+1}열에서 순차 붙여넣기 시작")

            # 현재 위치 업데이트
            self.current_paste_position = {"row": target_row, "col": target_col}

            # 데이터 그리드에서 해당 셀 선택 표시 (이미 선택되어 있지만 명시적으로)
            if hasattr(self, 'data_grid') and self.data_grid:
                self.data_grid.set_current_position(target_row, target_col)

            # 순차 데이터 먼저 준비 (현재 위치 기준으로)
            self.prepare_sequential_data()

            # 붙여넣기 컨트롤러 설정 및 시작
            if hasattr(self, 'paste_controller') and self.paste_controller:
                from core.paste_controller import PasteDirection
                controller_direction = PasteDirection.HORIZONTAL if self.paste_direction == "horizontal" else PasteDirection.VERTICAL

                # 현재 그리드 데이터로 paste_controller 업데이트
                self.paste_controller.set_data(
                    grid_data=self.clipboard_manager.rows,
                    headers=self.clipboard_manager.headers,
                    direction=controller_direction,
                    start_row=target_row,
                    start_col=target_col
                )

                # 순차 붙여넣기 시작
                self.paste_controller.start_sequence()
                print(f"[AUTO_START_CURRENT] 붙여넣기 컨트롤러 시작됨 (시작위치: {target_row}, {target_col})")

        except Exception as e:
            print(f"현재 셀에서 자동 시작 오류: {e}")

    def closeEvent(self, event):
        """창 닫기 시 정리 작업"""
        try:
            # 키보드 훅 정리
            self.keyboard_manager.stop()
            
            # 붙여넣기 컨트롤러 정리
            self.paste_controller.stop_sequence()
            
            # 설정 저장
            self.save_settings()
            
            print("CTRL_V_Viva가 정상적으로 종료됩니다.")
            event.accept()
            
        except Exception as e:
            print(f"종료 처리 오류: {e}")
            event.accept()


def main():
    """메인 실행 함수"""
    app = QApplication(sys.argv)
    app.setApplicationName("CTRL_V_Viva")
    app.setApplicationVersion("1.0.0")
    
    # 메인 윈도우 생성 및 표시
    window = MainWindow()
    window.show()
    
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())