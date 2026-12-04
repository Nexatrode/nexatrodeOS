"""Compile and exercise the physical child panel with its actual feature enabled."""
import os,unittest
os.environ['SUNFISH_STORAGE_PAINT_PANEL']='1'
from sunfish_storage_gap_panel_test import Panel
if __name__=='__main__':unittest.main()
