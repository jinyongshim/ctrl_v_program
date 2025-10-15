"""
CTRL_V_Viva - 설정 관리자
JSON 설정 파일을 읽고 쓰는 기능을 제공하는 모듈
"""

import json
from pathlib import Path
from typing import Any, Dict


class ConfigManager:
    """설정 파일 관리 클래스"""
    
    def __init__(self, config_dir: str = "config"):
        """
        ConfigManager 초기화
        
        Args:
            config_dir: 설정 파일들이 위치한 디렉터리 경로
        """
        # 현재 스크립트 기준으로 프로젝트 루트 찾기
        self.project_root = Path(__file__).parent.parent.parent
        self.config_dir = self.project_root / config_dir
        
        # 설정 파일 경로
        self.config_file = self.config_dir / "config.json"
        
        # 현재 설정 데이터
        self.config_data: Dict[str, Any] = {}
        
        # 기본 설정값
        self.default_config = {
            "app_info": {
                "name": "CTRL_V_Viva",
                "author": "심진용",
                "version": "1.0.0",
                "description": "순차적 엑셀 데이터 붙여넣기 프로그램"
            },
            "paste_settings": {
                "direction": "horizontal",
                "after_paste_action": "none",
                "duplicate_prevention_delay": 10
            },
            "auto_import_settings": {
                "enabled": False,
                "count": 3
            },
            "delete_settings": {
                "row_delete_indices": "",
                "col_delete_indices": ""
            },
            "misc_settings": {
                "window_position": {
                    "x": 100,
                    "y": 100
                },
                "window_size": {
                    "width": 1100,
                    "height": 900
                }
            }
        }
        
        
        # 설정 초기 로드
        self.load_config()
    
    def ensure_config_dir(self):
        """설정 디렉터리 존재 확인 및 생성"""
        self.config_dir.mkdir(parents=True, exist_ok=True)
    
    def load_config(self) -> bool:
        """
        설정 파일 로드
        
        Returns:
            bool: 로드 성공 여부
        """
        try:
            self.ensure_config_dir()
            
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                
                # 기본 설정과 병합 (누락된 키 추가)
                self.config_data = self._merge_configs(self.default_config, loaded_config)
                
                # 병합된 설정을 다시 저장 (누락된 키 보완)
                self.save_config()
                
                return True
            else:
                # 설정 파일이 없으면 기본 설정으로 생성
                self.config_data = self.default_config.copy()
                self.save_config()
                return True
                
        except Exception as e:
            print(f"설정 파일 로드 오류: {e}")
            self.config_data = self.default_config.copy()
            return False
    
    def save_config(self) -> bool:
        """
        설정 파일 저장
        
        Returns:
            bool: 저장 성공 여부
        """
        try:
            self.ensure_config_dir()
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config_data, f, ensure_ascii=False, indent=2)
            
            return True
            
        except Exception as e:
            print(f"설정 파일 저장 오류: {e}")
            return False
    
    
    
    def _merge_configs(self, default: Dict[str, Any], loaded: Dict[str, Any]) -> Dict[str, Any]:
        """
        기본 설정과 로드된 설정을 병합
        
        Args:
            default: 기본 설정
            loaded: 로드된 설정
            
        Returns:
            Dict[str, Any]: 병합된 설정
        """
        merged = default.copy()
        
        for key, value in loaded.items():
            if key in merged:
                if isinstance(value, dict) and isinstance(merged[key], dict):
                    merged[key] = self._merge_configs(merged[key], value)
                else:
                    merged[key] = value
            else:
                merged[key] = value
        
        return merged
    
    def get(self, key_path: str, default_value: Any = None) -> Any:
        """
        점 표기법으로 설정값 가져오기
        
        Args:
            key_path: 점으로 구분된 키 경로 (예: "paste_settings.direction")
            default_value: 키가 없을 때 반환할 기본값
            
        Returns:
            Any: 설정값
        """
        try:
            keys = key_path.split('.')
            value = self.config_data
            
            for key in keys:
                value = value[key]
            
            return value
            
        except (KeyError, TypeError):
            return default_value
    
    def set(self, key_path: str, value: Any) -> bool:
        """
        점 표기법으로 설정값 변경
        
        Args:
            key_path: 점으로 구분된 키 경로
            value: 설정할 값
            
        Returns:
            bool: 설정 성공 여부
        """
        try:
            keys = key_path.split('.')
            current = self.config_data
            
            # 마지막 키를 제외하고 경로를 따라 이동
            for key in keys[:-1]:
                if key not in current:
                    current[key] = {}
                current = current[key]
            
            # 마지막 키에 값 설정
            current[keys[-1]] = value
            return True
            
        except Exception as e:
            print(f"설정값 변경 오류: {e}")
            return False
    
    def reset_config(self) -> bool:
        """
        설정을 기본값으로 초기화
        
        Returns:
            bool: 초기화 성공 여부
        """
        try:
            self.config_data = self.default_config.copy()
            return self.save_config()
        except Exception as e:
            print(f"설정 초기화 오류: {e}")
            return False
    
    def get_app_info(self) -> Dict[str, str]:
        """애플리케이션 정보 반환"""
        return self.get("app_info", {})
    
    def get_paste_settings(self) -> Dict[str, Any]:
        """붙여넣기 설정 반환"""
        return self.get("paste_settings", {})
    
    
    def get_window_settings(self) -> Dict[str, Any]:
        """창 설정 반환"""
        return {
            "position": self.get("misc_settings.window_position", {"x": 100, "y": 100}),
            "size": self.get("misc_settings.window_size", {"width": 1100, "height": 900})
        }

    def get_delete_settings(self) -> Dict[str, str]:
        """삭제 설정 반환"""
        return {
            "row_delete_indices": self.get("delete_settings.row_delete_indices", ""),
            "col_delete_indices": self.get("delete_settings.col_delete_indices", "")
        }


if __name__ == "__main__":
    config = ConfigManager()
    print(f"앱 이름: {config.get('app_info.name')}")
    print(f"붙여넣기 방향: {config.get('paste_settings.direction')}")
    print(f"딜레이: {config.get('paste_settings.duplicate_prevention_delay')}")