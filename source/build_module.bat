@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHON=C:\Python27\python.exe"
if not exist "%PYTHON%" (
  echo Missing Python 2.7 at "%PYTHON%"
  exit /b 1
)
@del Process_Log.txt
echo Getting Misc Files .........
copy ".\misc files\*.*" ".\" >>Process_Log.txt
echo Start Processing...
echo ______________________________
echo.
"%PYTHON%" process_init.py || exit /b 1
"%PYTHON%" process_global_variables.py || exit /b 1
"%PYTHON%" process_strings.py || exit /b 1
"%PYTHON%" process_skills.py || exit /b 1
"%PYTHON%" process_music.py || exit /b 1
"%PYTHON%" process_animations.py || exit /b 1
"%PYTHON%" process_meshes.py || exit /b 1
"%PYTHON%" process_sounds.py || exit /b 1
"%PYTHON%" process_skins.py || exit /b 1
"%PYTHON%" process_map_icons.py || exit /b 1
"%PYTHON%" process_factions.py || exit /b 1
"%PYTHON%" process_items.py || exit /b 1
"%PYTHON%" process_scenes.py || exit /b 1
"%PYTHON%" process_troops.py || exit /b 1
"%PYTHON%" process_particle_sys.py || exit /b 1
"%PYTHON%" process_scene_props.py || exit /b 1
"%PYTHON%" process_tableau_materials.py || exit /b 1
"%PYTHON%" process_presentations.py || exit /b 1
"%PYTHON%" process_party_tmps.py || exit /b 1
"%PYTHON%" process_parties.py || exit /b 1
"%PYTHON%" process_quests.py || exit /b 1
"%PYTHON%" process_info_pages.py || exit /b 1
"%PYTHON%" process_scripts.py || exit /b 1
"%PYTHON%" process_mission_tmps.py || exit /b 1
"%PYTHON%" process_game_menus.py || exit /b 1
"%PYTHON%" process_simple_triggers.py || exit /b 1
"%PYTHON%" process_dialogs.py || exit /b 1
"%PYTHON%" process_global_variables_unused.py || exit /b 1
"%PYTHON%" process_postfx.py || exit /b 1
@del header_*.py
copy ".\ID_*.py" ".\misc files\" >>Process_Log.txt
@del ID_*.py
@del process_*.py
if exist *.pyc del *.pyc
echo.
echo All Finish ...
echo Cleaning up...
echo ______________________________
echo.
echo Script processing has ended.
if /i not "%~1"=="--no-pause" pause