import os
import sys

sys.path.insert(0, os.path.abspath('../../'))
extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.napoleon',
    'sphinx.ext.viewcode',
    'sphinx.ext.intersphinx',
    'sphinx.ext.todo',
]
todo_include_todos = True
intersphinx_mapping = {
    'pyside': ('https://doc.qt.io/qtforpython-6/', None),
}
html_theme = "sphinx_rtd_theme"
# html_theme = "alabaster"
language = 'ru'
project = 'ReminderApp'
copyright = '2025, SheldonPuker Corparation'
author = 'SheldonPuker'
release = '1.0.0'