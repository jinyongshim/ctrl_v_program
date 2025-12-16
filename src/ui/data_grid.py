"""
CTRL_V_Viva - 데이터 그리드 위젯
엑셀 형태의 데이터를 표시하고 상태를 관리하는 그리드 컴포넌트
"""

from PyQt6.QtWidgets import (
    QWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QHBoxLayout,
    QHeaderView, QLabel, QPushButton, QFrame, QMenu, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor, QFont, QAction, QKeySequence
from typing import List, Optional, Tuple, Any


class DataGridWidget(QWidget):
    """데이터 그리드 표시 위젯"""
    
    # 시그널 정의
    cell_clicked = pyqtSignal(int, int)  # 셀 클릭 시 (row, col)
    cell_double_clicked = pyqtSignal(int, int)  # 셀 더블클릭 시
    data_changed = pyqtSignal()  # 데이터 변경 시
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # 데이터 저장
        self.headers: List[str] = []
        self.data_rows: List[List[str]] = []
        
        # 상태 관리
        self.completed_cells: List[Tuple[int, int]] = []  # 완료된 셀 위치
        self.current_position: Optional[Tuple[int, int]] = None  # 현재 위치
        self.highlight_mode = "row_first"  # "row_first" 또는 "column_first"

        # 일괄 선택 모드 (전체 선택)
        self.bulk_selected = False  # 전체 셀이 선택된 상태

        # 편집 기능을 위한 상태
        self.selected_column = -1  # 선택된 열 (-1은 선택 없음)
        self.selected_row = -1     # 선택된 행 (-1은 선택 없음)
        
        # 색상 설정 (더 눈에 띄는 색상으로 변경)
        self.colors = {
            "normal": QColor("#FFFFFF"),
            "completed": QColor("#4CAF50"),  # 진한 초록색 - 더 명확하게 보이도록
            "current": QColor("#FFC107"),    # 진한 노란색 - 더 명확하게 보이도록
            "header": QColor("#F0F0F0"),     # 연한 회색
            "selected": QColor("#E3F2FD"),   # 연한 파란색
            "border": QColor("#C0C0C0")      # 회색 테두리
        }
        
        # UI 초기화
        self.init_ui()
        self.setup_grid()
        self.apply_styles()
    
    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # 상단 정보 패널
        self.create_info_panel(layout)
        
        # 테이블 위젯
        self.table = QTableWidget()
        layout.addWidget(self.table, 1)  # stretch factor 1
        
        # 하단 상태 패널
        self.create_status_panel(layout)
    
    def create_info_panel(self, parent_layout):
        """상단 정보 패널 생성"""
        info_frame = QFrame()
        info_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        info_frame.setMaximumHeight(60)
        
        info_layout = QHBoxLayout(info_frame)
        
        # 데이터 정보 라벨
        self.data_info_label = QLabel("데이터 없음")
        self.data_info_label.setFont(QFont("맑은 고딕", 10, QFont.Weight.Bold))
        
        # 선택된 셀 정보 라벨 추가
        self.selected_cell_label = QLabel("선택된 셀: 없음")
        self.selected_cell_label.setFont(QFont("맑은 고딕", 9))
        self.selected_cell_label.setStyleSheet("color: #666666; padding: 2px;")
        
        info_layout.addWidget(self.data_info_label)
        info_layout.addStretch()
        info_layout.addWidget(self.selected_cell_label)
        
        parent_layout.addWidget(info_frame)
    
    def create_status_panel(self, parent_layout):
        """하단 상태 패널 생성"""
        status_frame = QFrame()
        status_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        status_frame.setMaximumHeight(40)
        
        status_layout = QHBoxLayout(status_frame)
        
        # 진행률 표시만
        self.progress_label = QLabel("진행률: 0%")
        
        status_layout.addStretch()
        status_layout.addWidget(self.progress_label)
        
        parent_layout.addWidget(status_frame)
    
    def setup_grid(self):
        """그리드 테이블 설정"""
        # 기본 설정
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectItems)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        
        # 헤더 설정 - 창 크기에 맞게 열 너비 자동 조정
        self.table.horizontalHeader().setStretchLastSection(True)  # 마지막 열이 남은 공간 채움
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)  # 모든 열이 균등하게 늘어남
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        self.table.verticalHeader().setDefaultSectionSize(35)  # 행 높이를 좀 더 크게
        
        # 스크롤바 정책 설정
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        # 이벤트 연결
        self.table.cellClicked.connect(self.on_cell_clicked)
        self.table.cellDoubleClicked.connect(self.on_cell_double_clicked)
        
        # 헤더 클릭 이벤트 연결
        self.table.horizontalHeader().sectionClicked.connect(self.on_header_clicked)
        self.table.verticalHeader().sectionClicked.connect(self.on_row_header_clicked)
        self.table.verticalHeader().sectionClicked.connect(self.on_row_header_clicked)
        
        # 헤더 컨텍스트 메뉴 설정
        self.table.horizontalHeader().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.horizontalHeader().customContextMenuRequested.connect(self.show_column_header_context_menu)
        
        self.table.verticalHeader().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.verticalHeader().customContextMenuRequested.connect(self.show_row_header_context_menu)
        
        # 키보드 이벤트를 위한 포커스 설정
        self.table.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        
        # 편집 비활성화
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    
    def apply_styles(self):
        """스타일 적용"""
        self.table.setStyleSheet(f"""
            QTableWidget {{
                gridline-color: {self.colors['border'].name()};
                selection-background-color: #E3F2FD;
                alternate-background-color: #FAFAFA;
            }}
            QTableWidget::item {{
                padding: 0px;
                border: none;
                color: #000000;
            }}
            QTableWidget::item:selected {{
                background-color: #2196F3 !important;
                color: #FFFFFF !important;
                border: 3px solid #1976D2;
                font-weight: bold;
            }}
            QHeaderView::section {{
                background-color: {self.colors['header'].name()};
                padding: 5px;
                border: 1px solid {self.colors['border'].name()};
                font-weight: bold;
            }}
        """)
    
    def set_data(self, headers: List[str], rows: List[List[str]]):
        """
        그리드에 데이터 설정
        
        Args:
            headers: 헤더 목록
            rows: 데이터 행 목록
        """
        self.headers = headers.copy()
        self.data_rows = [row.copy() for row in rows]
        
        # 테이블 완전 초기화 - 더 강력한 방법
        self.table.clearContents()
        self.table.clear()
        
        # 모든 행과 열 제거
        while self.table.rowCount() > 0:
            self.table.removeRow(0)
        while self.table.columnCount() > 0:
            self.table.removeColumn(0)
            
        # 헤더도 완전히 초기화
        self.table.setHorizontalHeaderLabels([])
        self.table.setVerticalHeaderLabels([])
        
        # 테이블 크기 재설정
        self.table.setRowCount(len(rows))
        self.table.setColumnCount(len(headers))
        
        # 헤더 재설정
        self.table.setHorizontalHeaderLabels(headers)
        
        # 데이터 채우기
        for row_idx, row_data in enumerate(rows):
            for col_idx, cell_data in enumerate(row_data):
                # 원본 데이터를 그대로 표시 (잘림 제거)
                cell_text = str(cell_data)

                item = QTableWidgetItem(cell_text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                # 긴 텍스트의 경우 툴팁에도 표시 (사용자 편의)
                if len(cell_text) > 20:
                    item.setToolTip(f"전체 데이터: {cell_text}")

                self.table.setItem(row_idx, col_idx, item)
        
        # 상태 초기화
        self.completed_cells.clear()
        self.current_position = None
        
        # UI 업데이트
        self.update_info_label()
        self.update_cell_colors()
        
        # 테이블 크기 조정
        self.resize_table_to_content()
        
        # 시그널 발생
        self.data_changed.emit()
    
    def resize_table_to_content(self):
        """테이블을 UI에 맞게 적응적으로 크기 조정"""
        try:
            # 테이블이 비어있으면 처리하지 않음
            if self.table.rowCount() == 0 or self.table.columnCount() == 0:
                return
            
            # 고정 크기 해제 - 부모 위젯에 맞게 조정되도록
            self.table.setMaximumSize(16777215, 16777215)  # Qt 기본 최대값
            self.table.setMinimumSize(300, 200)
            
            # 기본 문자 크기 계산을 위한 폰트 메트릭
            from PyQt6.QtGui import QFontMetrics
            font = self.table.font()
            font_metrics = QFontMetrics(font)
            
            # 사용 가능한 테이블 폭 계산 (부모 위젯 크기 기준)
            available_width = self.width() - 40  # 여백 고려
            if available_width < 300:
                available_width = 300
            
            # 각 열별로 데이터 기반 최적 폭 계산
            column_widths = []
            total_content_width = 0
            
            for col in range(self.table.columnCount()):
                max_length = 0
                max_text = ""
                
                # 헤더 텍스트 길이 확인
                if col < len(self.headers):
                    header_text = self.headers[col]
                    if len(header_text) > max_length:
                        max_length = len(header_text)
                        max_text = header_text
                
                # 데이터 셀들의 텍스트 길이 확인
                for row in range(self.table.rowCount()):
                    item = self.table.item(row, col)
                    if item:
                        cell_text = item.text()
                        if len(cell_text) > max_length:
                            max_length = len(cell_text)
                            max_text = cell_text
                
                # 글자 수 기반 이상적 폭 계산 (컴팩트 크기)
                if max_length == 0:
                    ideal_width = 20
                else:
                    # 실제 텍스트 폭 계산
                    text_width = font_metrics.horizontalAdvance(max_text)
                    ideal_width = text_width + 10  # 적당한 여백 추가

                # 최소/최대 폭 제한 (컴팩트 범위)
                ideal_width = max(20, min(ideal_width, 100))
                column_widths.append(ideal_width)
                total_content_width += ideal_width
            
            # 사용 가능한 폭에 맞게 열 폭 조정
            if total_content_width > available_width:
                # 내용이 너무 크면 비례 축소 (스크롤바 표시)
                scale_factor = available_width / total_content_width
                for col in range(self.table.columnCount()):
                    scaled_width = max(20, int(column_widths[col] * scale_factor))  # 컴팩트 최소값
                    self.table.setColumnWidth(col, scaled_width)
                    print(f"[COLUMN_RESIZE] 열 {col+1}: 축소 적용 {column_widths[col]}px → {scaled_width}px")
            else:
                # 여유가 있으면 내용에 맞는 크기 또는 균등 분배
                remaining_width = available_width - total_content_width
                columns_count = self.table.columnCount()
                
                if remaining_width > 50:  # 여유가 충분하면 균등 분배
                    extra_per_column = remaining_width // columns_count
                    for col in range(self.table.columnCount()):
                        final_width = column_widths[col] + extra_per_column
                        self.table.setColumnWidth(col, final_width)
                        print(f"[COLUMN_RESIZE] 열 {col+1}: 확장 적용 {column_widths[col]}px → {final_width}px")
                else:
                    # 여유가 적으면 내용 크기 그대로
                    for col in range(self.table.columnCount()):
                        self.table.setColumnWidth(col, column_widths[col])
                        print(f"[COLUMN_RESIZE] 열 {col+1}: 기본 크기 {column_widths[col]}px")
            
            print(f"[TABLE_RESIZE] 사용가능폭: {available_width}px, 내용폭: {total_content_width}px")
            
        except Exception as e:
            print(f"테이블 크기 조정 오류: {e}")
    
    def set_current_position(self, row: int, col: int):
        """
        현재 위치 설정
        
        Args:
            row: 행 인덱스 (-1이면 현재 위치 제거)
            col: 열 인덱스
        """
        # 위치 제거 요청 (-1, -1)
        if row == -1 and col == -1:
            self.current_position = None
            self.update_cell_colors()
            return
            
        # 유효한 위치인지 확인
        if (0 <= row < len(self.data_rows) and 
            0 <= col < len(self.headers)):
            
            self.current_position = (row, col)
            self.update_cell_colors()
            
            # 해당 셀로 스크롤
            item = self.table.item(row, col)
            if item:
                self.table.scrollToItem(
                    item,
                    QTableWidget.ScrollHint.PositionAtCenter
                )
    
    def mark_cell_completed(self, row: int, col: int):
        """
        셀을 완료로 표시하고 다음 셀로 이동
        
        Args:
            row: 행 인덱스
            col: 열 인덱스
        """
        print(f"[GRID_MARK] 완료 표시 요청: ({row}, {col})")
        print(f"[GRID_MARK] 데이터 크기: {len(self.data_rows)}x{len(self.headers)}")
        
        if (0 <= row < len(self.data_rows) and 
            0 <= col < len(self.headers)):
            
            if (row, col) not in self.completed_cells:
                self.completed_cells.append((row, col))
                print(f"[GRID_MARK] 완료 셀 추가: ({row}, {col})")
            else:
                print(f"[GRID_MARK] 이미 완료된 셀: ({row}, {col})")
            
            print(f"[GRID_MARK] 현재 완료된 셀들: {self.completed_cells}")
            
            # 진행률 업데이트
            self.update_progress()
            
            # 다음 셀로 자동 이동
            self.move_selection_to_next_cell()
        else:
            print(f"[GRID_MARK] 유효하지 않은 위치: ({row}, {col}), 데이터 범위: {len(self.data_rows)}x{len(self.headers)}")
    
    def update_cell_colors(self):
        """셀 선택 커서 이동으로 변경 - 색깔 대신 선택 표시"""
        print(f"[SELECTION_UPDATE] 셀 선택 업데이트 시작")
        print(f"[SELECTION_UPDATE] 테이블 크기: {self.table.rowCount()}x{self.table.columnCount()}")
        print(f"[SELECTION_UPDATE] 완료된 셀들: {self.completed_cells}")
        
        # 현재 위치가 있으면 해당 셀을 선택
        if self.current_position:
            row, col = self.current_position
            if 0 <= row < self.table.rowCount() and 0 <= col < self.table.columnCount():
                print(f"[SELECTION_UPDATE] 현재 위치로 셀 선택: ({row}, {col})")
                
                # 해당 셀을 선택
                self.table.setCurrentCell(row, col)
                
                # 해당 셀로 스크롤
                item = self.table.item(row, col)
                if item:
                    self.table.scrollToItem(
                        item,
                        QTableWidget.ScrollHint.PositionAtCenter
                    )
                
                # 선택된 셀 정보 업데이트
                self.update_selected_cell_info(row, col)
                
                print(f"[SELECTION_UPDATE] 셀 선택 완료: ({row}, {col})")
            else:
                print(f"[SELECTION_UPDATE] 유효하지 않은 위치: ({row}, {col})")
        else:
            print(f"[SELECTION_UPDATE] 현재 위치 없음 - 선택 해제")
            self.table.clearSelection()
        
        print(f"[SELECTION_UPDATE] 선택 업데이트 완료, 완료된 셀: {len(self.completed_cells)}개")
    
    def set_paste_direction(self, direction: str):
        """
        붙여넣기 방향에 따라 highlight_mode 설정

        Args:
            direction: "vertical" 또는 "horizontal"
        """
        if direction == "vertical":
            self.highlight_mode = "column_first"
            print(f"[GRID_DIRECTION] 방향 설정: 세로 (column_first)")
        else:
            self.highlight_mode = "row_first"
            print(f"[GRID_DIRECTION] 방향 설정: 가로 (row_first)")

    def reset_for_direction_change(self):
        """
        방향 변경 시 UI 상태 초기화
        """
        print(f"[GRID_RESET] 방향 변경으로 UI 상태 초기화")

        # 완료된 셀 초기화
        self.completed_cells.clear()

        # 현재 위치를 (0, 0)으로 리셋
        self.current_position = (0, 0)

        # UI 업데이트
        self.update_cell_colors()
        self.update_progress()

        print(f"[GRID_RESET] 초기화 완료 - 시작 위치: (0, 0)")

    def move_selection_to_next_cell(self):
        """다음 셀로 선택 커서 이동"""
        if not self.data_rows or not self.headers:
            return

        total_rows = len(self.data_rows)
        total_cols = len(self.headers)

        if self.current_position is None:
            # 처음 시작 - (0, 0)으로 이동
            next_row, next_col = 0, 0
        else:
            current_row, current_col = self.current_position

            # 행 우선 순서로 다음 셀 계산
            if self.highlight_mode == "row_first":
                next_col = current_col + 1
                next_row = current_row

                # 열이 끝에 도달하면 다음 행으로
                if next_col >= total_cols:
                    next_col = 0
                    next_row = current_row + 1

                # 모든 셀을 완료했으면 처음으로 돌아가기
                if next_row >= total_rows:
                    next_row, next_col = 0, 0

            else:  # column_first
                next_row = current_row + 1
                next_col = current_col

                # 행이 끝에 도달하면 다음 열로
                if next_row >= total_rows:
                    next_row = 0
                    next_col = current_col + 1

                # 모든 셀을 완료했으면 처음으로 돌아가기
                if next_col >= total_cols:
                    next_row, next_col = 0, 0

        print(f"[SELECTION_MOVE] 다음 셀로 이동: ({next_row}, {next_col})")
        self.set_current_position(next_row, next_col)
    
    def update_info_label(self):
        """정보 라벨 업데이트"""
        if not self.data_rows:
            self.data_info_label.setText("데이터 없음")
        else:
            total_cells = len(self.data_rows) * len(self.headers)
            self.data_info_label.setText(
                f"{len(self.data_rows)}행 x {len(self.headers)}열 "
                f"(총 {total_cells}개 셀)"
            )
    
    def update_progress(self):
        """진행률 업데이트"""
        if not self.data_rows:
            self.progress_label.setText("진행률: 0%")
            return
        
        total_cells = len(self.data_rows) * len(self.headers)
        completed_count = len(self.completed_cells)
        
        if total_cells > 0:
            progress = (completed_count / total_cells) * 100
            self.progress_label.setText(f"진행률: {progress:.1f}% ({completed_count}/{total_cells})")
        else:
            self.progress_label.setText("진행률: 0%")
    
    def get_cell_data(self, row: int, col: int) -> str:
        """
        특정 셀의 원본 데이터 반환 (표시용이 아닌 전체 데이터)
        
        Args:
            row: 행 인덱스
            col: 열 인덱스
            
        Returns:
            str: 셀의 원본 데이터 (10글자 제한 없이)
        """
        if (0 <= row < len(self.data_rows) and 
            0 <= col < len(self.data_rows[row])):
            return str(self.data_rows[row][col])
        return ""
    
    def is_cell_completed(self, row: int, col: int) -> bool:
        """
        셀이 완료 상태인지 확인
        
        Args:
            row: 행 인덱스
            col: 열 인덱스
            
        Returns:
            bool: 완료 여부
        """
        return (row, col) in self.completed_cells
    
    def get_completion_status(self) -> dict:
        """
        완료 상태 정보 반환
        
        Returns:
            dict: 완료 상태 정보
        """
        if not self.data_rows:
            return {
                "total_cells": 0,
                "completed_cells": 0,
                "progress_percentage": 0.0,
                "is_complete": True
            }
        
        total_cells = len(self.data_rows) * len(self.headers)
        completed_count = len(self.completed_cells)
        progress = (completed_count / total_cells * 100) if total_cells > 0 else 0
        
        return {
            "total_cells": total_cells,
            "completed_cells": completed_count,
            "progress_percentage": progress,
            "is_complete": completed_count >= total_cells
        }
    
    def set_color_theme(self, colors: dict):
        """
        색상 테마 설정
        
        Args:
            colors: 색상 딕셔너리
        """
        self.colors.update(colors)
        self.apply_styles()
        self.update_cell_colors()
    
    @pyqtSlot()
    def reset_completion_status(self):
        """완료 상태 초기화"""
        self.completed_cells.clear()
        self.current_position = None
        self.bulk_selected = False
        self.update_cell_colors()
        self.update_progress()

    def select_all_cells(self):
        """
        전체 셀 선택 (일괄 붙여넣기 모드)
        파란색으로 전체 셀 표시
        """
        if not self.data_rows or not self.headers:
            print("[GRID_SELECT_ALL] 데이터가 없습니다.")
            return

        self.bulk_selected = True
        self.current_position = None  # 현재 위치 해제

        # 전체 셀 선택
        self.table.setSelectionMode(QTableWidget.SelectionMode.MultiSelection)
        self.table.selectAll()

        # 정보 라벨 업데이트
        total_cells = len(self.data_rows) * len(self.headers)
        self.selected_cell_label.setText(f"전체 선택: {total_cells}개 셀 (일괄 붙여넣기 모드)")

        print(f"[GRID_SELECT_ALL] 전체 선택 완료: {total_cells}개 셀")

    def deselect_all_cells(self):
        """
        전체 선택 해제 (순차 붙여넣기 모드로 전환)
        """
        self.bulk_selected = False

        # 선택 모드 원복
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.clearSelection()

        # 정보 라벨 업데이트
        self.selected_cell_label.setText("선택된 셀: 없음 (순차 붙여넣기 모드)")

        print("[GRID_DESELECT_ALL] 전체 선택 해제 - 순차 모드로 전환")

    def is_bulk_mode(self) -> bool:
        """일괄 선택 모드인지 확인"""
        return self.bulk_selected

    @pyqtSlot(int, int)
    def on_cell_clicked(self, row: int, col: int):
        """셀 클릭 이벤트 처리"""
        print(f"[GRID_CLICK] 셀 클릭됨: ({row}, {col})")

        # 일괄 선택 모드였으면 해제하고 순차 모드로 전환
        if self.bulk_selected:
            print("[GRID_CLICK] 일괄 모드 해제 -> 순차 모드로 전환")
            self.deselect_all_cells()

        # 현재 위치 업데이트
        self.set_current_position(row, col)

        # 클릭된 셀의 데이터 표시
        self.update_selected_cell_info(row, col)

        # 외부에 이벤트 전달
        self.cell_clicked.emit(row, col)
    
    def update_selected_cell_info(self, row: int, col: int):
        """선택된 셀 정보 업데이트"""
        try:
            cell_data = ""
            if (0 <= row < len(self.data_rows) and 
                0 <= col < len(self.data_rows[row])):
                cell_data = str(self.data_rows[row][col])
            
            if cell_data:
                self.selected_cell_label.setText(f"선택된 셀: {row+1}행 {col+1}열 = '{cell_data}'")
            else:
                self.selected_cell_label.setText(f"선택된 셀: {row+1}행 {col+1}열 = (빈 셀)")
                
            print(f"[GRID_CELL_INFO] 셀 정보 업데이트: ({row+1}, {col+1}) = '{cell_data}'")
        except Exception as e:
            self.selected_cell_label.setText("선택된 셀: 오류")
            print(f"[GRID_CELL_INFO] 셀 정보 업데이트 오류: {e}")
    
    @pyqtSlot(int, int)
    def on_cell_double_clicked(self, row: int, col: int):
        """셀 더블클릭 이벤트 처리"""
        self.cell_double_clicked.emit(row, col)
    
    def clear_data(self):
        """데이터 초기화"""
        self.table.clear()
        self.table.setRowCount(0)
        self.table.setColumnCount(0)
        
        self.headers.clear()
        self.data_rows.clear()
        self.completed_cells.clear()
        self.current_position = None
        
        self.update_info_label()
        self.update_progress()
        
        self.data_changed.emit()
    
    def export_completion_status(self) -> dict:
        """
        완료 상태를 딕셔너리로 내보내기
        
        Returns:
            dict: 완료 상태 데이터
        """
        return {
            "completed_cells": self.completed_cells.copy(),
            "current_position": self.current_position,
            "total_cells": len(self.data_rows) * len(self.headers) if self.data_rows else 0,
            "headers": self.headers.copy(),
            "data_shape": {
                "rows": len(self.data_rows),
                "cols": len(self.headers)
            }
        }
    
    def import_completion_status(self, status_data: dict):
        """
        완료 상태를 딕셔너리에서 가져오기
        
        Args:
            status_data: 완료 상태 데이터
        """
        if "completed_cells" in status_data:
            self.completed_cells = status_data["completed_cells"].copy()
        
        if "current_position" in status_data:
            self.current_position = status_data["current_position"]
        
        self.update_cell_colors()
        self.update_progress()
    
    def on_header_clicked(self, logical_index: int):
        """열 헤더 클릭 이벤트"""
        self.selected_column = logical_index
        self.selected_row = -1  # 행 선택 해제
        print(f"열 {logical_index + 1} 선택됨")
        
        # 시각적 피드백을 위해 열 전체 선택
        self.table.selectColumn(logical_index)
    
    def on_row_header_clicked(self, logical_index: int):
        """행 헤더 클릭 이벤트"""
        self.selected_row = logical_index
        self.selected_column = -1  # 열 선택 해제
        print(f"행 {logical_index + 1} 선택됨")
        
        # 시각적 피드백을 위해 행 전체 선택
        self.table.selectRow(logical_index)
    
    def show_column_header_context_menu(self, position):
        """열 헤더 컨텍스트 메뉴 표시"""
        # 클릭된 열 인덱스 찾기
        col_index = self.table.horizontalHeader().logicalIndexAt(position)
        if col_index >= 0:
            menu = QMenu(self)
            delete_action = QAction(f"열 {col_index + 1} 삭제", self)
            delete_action.triggered.connect(lambda: self.delete_column(col_index))
            menu.addAction(delete_action)
            
            # 헤더 기준으로 메뉴 위치 계산
            global_pos = self.table.horizontalHeader().mapToGlobal(position)
            menu.exec(global_pos)
    
    def show_row_header_context_menu(self, position):
        """행 헤더 컨텍스트 메뉴 표시"""
        # 클릭된 행 인덱스 찾기
        row_index = self.table.verticalHeader().logicalIndexAt(position)
        if row_index >= 0:
            menu = QMenu(self)
            delete_action = QAction(f"행 {row_index + 1} 삭제", self)
            delete_action.triggered.connect(lambda: self.delete_row(row_index))
            menu.addAction(delete_action)
            
            # 헤더 기준으로 메뉴 위치 계산
            global_pos = self.table.verticalHeader().mapToGlobal(position)
            menu.exec(global_pos)
    
    def keyPressEvent(self, event):
        """키보드 이벤트 처리"""
        if event.key() == Qt.Key.Key_Delete:
            if self.selected_column >= 0:
                self.delete_selected_column()
            elif self.selected_row >= 0:
                self.delete_selected_row()
            else:
                # 현재 선택된 셀의 열 삭제 (기본 동작)
                current_col = self.table.currentColumn()
                if current_col >= 0:
                    self.delete_column(current_col)
        else:
            super().keyPressEvent(event)
    
    def delete_selected_column(self):
        """선택된 열 삭제"""
        if self.selected_column >= 0:
            self.delete_column(self.selected_column)
    
    def delete_selected_row(self):
        """선택된 행 삭제"""
        if self.selected_row >= 0:
            self.delete_row(self.selected_row)
    
    def delete_column(self, col_index: int):
        """지정된 열 삭제"""
        if 0 <= col_index < len(self.headers):
            print(f"열 {col_index + 1} 삭제 실행")
            
            # 헤더 삭제
            removed_header = self.headers[col_index]
            del self.headers[col_index]
            
            # 모든 행에서 해당 열 데이터 삭제
            for row in self.data_rows:
                if col_index < len(row):
                    del row[col_index]
            
            # 완료된 셀 위치 조정
            self.completed_cells = [
                (row, col - 1 if col > col_index else col) 
                for row, col in self.completed_cells 
                if col != col_index and col - (1 if col > col_index else 0) >= 0
            ]
            
            # UI 업데이트
            self.set_data(self.headers, self.data_rows)
            self.selected_column = -1  # 선택 해제
            
            print(f"열 '{removed_header}' 삭제 완료")
            self.data_changed.emit()
    
    def delete_row(self, row_index: int):
        """지정된 행 삭제"""
        if 0 <= row_index < len(self.data_rows):
            print(f"행 {row_index + 1} 삭제 실행")
            
            # 행 데이터 삭제
            removed_row = self.data_rows[row_index]
            del self.data_rows[row_index]
            
            # 완료된 셀 위치 조정
            self.completed_cells = [
                (row - 1 if row > row_index else row, col) 
                for row, col in self.completed_cells 
                if row != row_index and row - (1 if row > row_index else 0) >= 0
            ]
            
            # UI 업데이트
            self.set_data(self.headers, self.data_rows)
            self.selected_row = -1  # 선택 해제
            
            print(f"행 {removed_row} 삭제 완료")
            self.data_changed.emit()


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    app = QApplication([])
    grid = DataGridWidget()
    grid.set_data(["이름", "나이"], [["홍길동", "25"], ["김철수", "30"]])
    grid.show()
    app.exec()