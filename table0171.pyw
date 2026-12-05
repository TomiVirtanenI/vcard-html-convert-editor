import re
from sys import path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import tkinter.font as tkfont
import importlib
import pandas as pd
#pd = importlib.import_module("pandas")

import pprint
import ast
import xml.etree.ElementTree as ET
import sys
import html
import unicodedata
import ctypes
from email import policy
from email.errors import MessageError
from email.message import EmailMessage
from email.parser import BytesParser
from html.parser import HTMLParser
import os
import subprocess
from pathlib import Path


class _EMLHTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden_depth += 1
        elif tag in ("address", "article", "br", "div", "h1", "h2",
                     "h3", "h4", "li", "p", "section", "tr"):
            if self.parts and not self.parts[-1].endswith("\n"):
                self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.hidden_depth:
            self.hidden_depth -= 1
        elif tag in ("address", "article", "br", "div", "h1", "h2",
                     "h3", "h4", "li", "p", "section", "tr"):
            if self.parts and not self.parts[-1].endswith("\n"):
                self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden_depth:
            self.parts.append(data)

class ODSViewerApp:
    @staticmethod
    def _finnish_texts():
        """Palauttaa kaikki suomalaiset käyttöliittymätekstit."""
        return {
            "window_title": "ODS Cell Viewer & Editor",
            "add_file": "Lisää tiedosto",
            "new_table": "Uusi taulukko",
            "new_table_column": "Sarake 1",
            "new_table_created": "Uusi tyhjä taulukko luotu.",
            "clear_all_tables": "Tyhjennä kaikki",
            "clear_all_tables_title": "Tyhjennä kaikki taulukot",
            "clear_all_tables_confirm": "Tyhjennetäänkö kaikki avoimet taulukot ohjelmasta? Lähdetiedostoja ei poisteta levyltä.",
            "clear_all_tables_done": "Kaikki avoimet taulukot tyhjennetty.",
            "save_changes": "Tallenna muutokset",
            "toggle_orientation": "Vaihda rivit/sarakkeet",
            "remove_duplicates": "Poista tuplat",
            "search": "Hae:",
            "eml": "EML:",
            "open_eml": "Avaa EML",
            "open_all_eml": "Lisää kaikki EML",
            "save_eml": "Tallenna EML",
            "save_all_eml": "Tallenna kaikki EML",
            "table": "Taulukko:",
            "first_row_header": "Ensimmäinen rivi on otsikko",
            "row": "Rivi",
            "tip": "Vinkki: Raahaa tiedosto tähän ikkunaan. Tuplaklikkaa solua muokataksesi.",
            "confirm_delete": "Vahvista poisto",
            "delete_selected_row": "Poistetaanko valittu rivi vain tästä taulukosta?",
            "row_deleted": "Rivi poistettu taulukosta.",
            "copy_row_to_table": "Kopioi rivi taulukkoon",
            "row_copied_to_table": "Rivi kopioitu taulukkoon: {table}",
            "save": "Tallenna",
            "cancel": "Peruuta",
            "save_all": "Tallenna kaikki",
            "new": "+ Uusi",
            "remove": "Poista",
            "attention": "Huomio",
            "no_data": "Ei tallennettavaa dataa.",
            "error": "Virhe",
            "done": "Valmis",
            "no_table": "Ei taulukkoa",
            "create_table_first": "Avaa tai luo taulukko ensin.",
            "column_selected": "Sarake valittu:",
            "copied_values": "Kopioitu {count} arvoa sarakkeesta '{column}'.",
            "no_duplicates": "Taulukossa ei ole tuplarivejä.",
            "remove_duplicates_confirm": "Poistetaanko aktiivisesta taulukosta {count} tuplariviä?",
            "duplicates_removed": "Poistettu {count} tuplariviä.",
            "new_column_title": "Uusi sarake",
            "new_column_prompt": "Anna uuden sarakkeen nimi:",
            "column_exists": "Sarake '{column}' on jo olemassa.",
            "column_added_at": "Sarake '{column}' lisätty sarakkeen '{at_column}' kohdalle.",
            "column_added_start": "Sarake '{column}' lisätty taulukon alkuun.",
            "row_added": "Uusi tyhjä rivi lisätty; valittu rivi siirtyi alaspain.",
            "drop_error_title": "Raahatun tiedoston avaaminen epaonnistui",
            "unsupported_drop_title": "Ei tuettu tiedosto",
            "unsupported_drop_message": "Namat tiedostot ohitettiin:",
            "drop_drag_unavailable": "Tiedostojen raahaus ei ole kaytettavissa",
            "no_eml_files": "Ei EML-tiedostoja",
            "no_eml_files_message": "Kansiosta eika sen alikansioista ei loytynyt .eml-tiedostoja:",
            "select_eml_table": "Valitse EML-taulukko",
            "open_eml_and_select": "Avaa EML-tiedostoja ja valitse EML viestit -valilehti.",
            "open_eml_and_select_row": "Avaa EML-viestit ensin ja valitse sitten yksi rivi.",
            "no_selected_eml": "Ei valittua EML-tietuetta",
            "select_eml_column": "Valitse EML-tiedoston sarake taulukosta.",
            "select_eml_row": "Valitse EML-tietueen rivi taulukosta.",
            "eml_open_title": "Avaa EML-sahkopostiviestit",
            "eml_open_all_title": "Valitse kansio, jonka EML-tiedostot lisätään",
            "eml_save_title": "Tallenna muokattu EML-tiedosto",
            "save_eml_dir_title": "Valitse kansio EML-tiedostojen tallennukseen",
            "attachment_folder_name_title": "Liitekansion nimi",
            "attachment_folder_name_prompt": "Anna liitteiden tallennuskansion nimi:",
            "attachment_folder_name_default": "_liitteet",
            "attachment_folder_name_invalid": "Virheellinen kansion nimi. Käytetään oletusnimeä '_liitteet'.",
            "eml_record_number_title": "EML-tietueen nimi",
            "eml_record_number_prompt": "Poistetaanko EML-tietueen nimen alusta järjestysnumero (esim. 01_)?",
            "no_eml_rows": "Ei EML-riveja",
            "open_eml_first": "Avaa ensin EML-tiedostoja EML-taulukkoon.",
            "eml_attachment_missing_title": "Ei liitetiedostoa",
            "eml_attachment_missing": "Liitetiedostoa ei loydy tallennetusta sijainnista.",
            "eml_attachment_not_found": "Liitetiedostoa ei loydy:",
            "eml_attachment_open_error": "Liitteen avaaminen epaonnistui",
            "show_in_explorer": "Nayta Resurssienhallinnassa:",
            "eml_body_editor_title": "Muokkaa EML body:",
            "new_empty_eml": "Uusi tyhja EML-tietuesarake lisatty ja valittu.",
            "existing_file": "Tiedosto on jo olemassa",
            "existing_file_message": "Valitse uusi tiedostonimi. Alkuperaista tiedostoa ei ylikirjoitettu.",
            "add_row_here": "Lisaa rivi tahan kohtaan",
            "delete_row": "Poista rivi vain taulukosta",
            "delete_column_confirm": "Haluatko varmasti poistaa sarakkeen '{column}'?",
            "delete_column_title": "Vahvista poisto",
            "search_active_title": "Haku aktiivinen",
            "save_searched_title": "Tallenna haetut tiedot",
            "unknown_extension": "Tuntematon tiedostopaate.",
            "save_failed": "Tallennus epaonnistui:",
            "save_done": "Tallennettiin {count} taulukkoa ({rows} rivia) tiedostoon:",
            "attachment_folder": "Avataan liitekansio:",
            "attachment_folder_explorer": "Avataan liitekansio Resurssienhallinnassa:",
            "attachment_shown": "Naytaa liite Resurssienhallinnassa:",
            "open_table_title": "Valitse taulukkolaskentatiedosto",
            "add_address": "+ Lisää uusi",
            "add_email": "+ Lisää sähköposti",
            "eml_body_missing_title": "EML-runkoa ei löytynyt",
            "eml_body_missing_message": "Valitussa EML-taulukossa ei ole Sisältö-saraketta.",
            "attachment_open_failed_title": "Liitteen avaaminen epäonnistui",
            "attachment_missing_title": "Ei liitetiedostoa",
            "attachment_missing_message": "Liitetiedostoa ei löydy tallennetusta sijainnista.",
            "attachment_not_found_message": "Liitetiedostoa ei löydy:",
            "eml_open_failed_title": "EML-tiedostojen avaaminen epäonnistui",
            "file_open_failed_title": "Tiedoston avaaminen epäonnistui",
            "unknown_extension": "Tuntematon tiedostopääte.",
            "save_failed_title": "Tallennus epäonnistui",
            "show_attachment_in_explorer": "Näytä Resurssienhallinnassa:",
            "open_attachment": "Avaa liite:",
            "drop_files_available_error": "Tiedostojen raahaus ei ole käytettävissä",
            "unsupported_file_title": "Ei tuettu tiedosto",
            "unsupported_file_message": "Nämä tiedostot ohitettiin:",
            "drop_open_failed_title": "Raahatun tiedoston avaaminen epäonnistui",
            "file_exists_title": "Tiedosto on jo olemassa",
            "file_exists_message": "Valitse uusi tiedostonimi. Alkuperäistä tiedostoa ei ylikirjoitettu.",
            "eml_save_failed_title": "EML-tiedoston tallennus epäonnistui",
            "some_eml_failed_title": "Jotkin EML-tiedostot eivät auenneet",
            "no_eml_rows_title": "Ei EML-rivejä",
            "no_eml_rows_message": "Avaa ensin EML-tiedostoja EML-taulukkoon.",
            "files_exist_title": "Tiedostot ovat jo olemassa",
            "batch_save_failed_title": "Sarjatallennuksessa oli virheitä",
            "save_complete_title": "Tallennus valmis",
            "language": "Kieli:",
            "language_fi": "Suomi",
            "language_en": "English",
            "status_row_added": "Uusi tyhjä rivi lisätty; valittu rivi siirtyi alaspäin.",
            "status_new_eml": "Uusi tyhjä EML-tietuesarake lisätty ja valittu.",
            "dialog_address_title": "Muokkaa osoitteita (Koti ja Työ)",
            "dialog_email_title": "Muokkaa sähköposteja",
            "vcard_version_title": "vCard-versio",
            "vcard_version_prompt": "Tallennetaanko muodossa vCard 4.0?\n(Ei = vCard 3.0)",
            "column_sort_asc": "Lajittele A-Ö: '{column}'",
            "column_sort_desc": "Lajittele Ö-A: '{column}'",
            "date_sort_asc": "Päivämääräjärjestys: vanhin ensin",
            "date_sort_desc": "Päivämääräjärjestys: uusin ensin",
            "date_sort_no_values": "Sarakkeessa ei ole tunnistettavia päivämääriä.",
            "date_sort_invalid_one": "{count} arvo siirrettiin loppuun, koska sitä ei tunnistettu päivämääräksi.",
            "date_sort_invalid_many": "{count} arvoa siirrettiin loppuun, koska niitä ei tunnistettu päivämääriksi.",
            "column_insert": "Lisää sarake kohtaan '{column}'",
            "column_delete": "Poista sarake '{column}'",
            "drop_error_title": "Raahatun tiedoston avaaminen epäonnistui",
            "drop_unavailable_title": "Tiedostojen raahaus ei ole käytettävissä",
            "unsupported_files_title": "Ei tuettu tiedosto",
            "unsupported_files_message": "Nämä tiedostot ohitettiin:",
            "drop_open_error_title": "Raahatun tiedoston avaaminen epäonnistui",
            "no_eml_files_title": "Ei EML-tiedostoja",
            "no_eml_files_message": "Kansiosta eikä sen alikansioista ei löytynyt .eml-tiedostoja:",
            "select_eml_record_title": "Ei valittua EML-tietuetta",
            "select_eml_row_message": "Valitse EML-tietueen rivi taulukosta.",
            "select_eml_first_message": "Avaa EML-viestit ensin ja valitse sitten yksi rivi.",
            "select_eml_column_message": "Valitse EML-tiedoston sarake taulukosta.",
            "file_exists_title": "Tiedosto on jo olemassa",
            "file_exists_message": "Valitse uusi tiedostonimi. Alkuperäistä tiedostoa ei ylikirjoitettu.",
            "files_exist_title": "Tiedostot ovat jo olemassa",
            "files_exist_message": "Tallennus keskeytetään. Valitse toinen kansio tai poista nämä tiedostot:",
            "batch_save_failed_title": "Sarjatallennuksessa oli virheitä",
            "save_complete_title": "Tallennus valmis",
            "save_filtered_eml": "Tallennetaanko vain haetut EML-tietueet ({count} / {total} kpl)?",
            "save_filtered_rows": "Tallennetaanko vain haetut rivit ({count} / {total} kpl)?",
            "save_other_sheets_warning": "Koska tallennat haetut tulokset, tiedostoon tallennetaan vain tämän välilehden hakutulokset (muita välilehtiä ei sisällytetä).\nJatketaanko?",
            "save_sheets_done": "Tallennettiin {count} taulukkoa ({rows} riviä) tiedostoon:\n{path}",
            "save_rows_done": "Haetut tiedot ({count} riviä) tallennettu:\n{path}",
            "eml_save_complete": "Tallennettiin {count} EML-tiedostoa kansioon:\n{folder}",
            "eml_batch_result": "Tallennettu: {saved} / {total}\nOhitettu, koska tiedosto oli jo olemassa: {skipped}\nVirheitä: {failed}\n\n{errors}",
            "eml_batch_saving": "Tallennetaan EML-tiedostoja: {processed} / {total}",
            "eml_batch_reading": "Luetaan EML-tiedostoja: {processed} / {total}",
            "eml_folder_exists": "Tallennus keskeytetään. Valitse toinen kansio tai poista nämä tiedostot:",
            "vcard_version_title": "vCard-versio",
            "vcard_version_prompt": "Tallennetaanko muodossa vCard 4.0?\n(Ei = vCard 3.0)",
            "all_files_filter": "Kaikki tiedostot",
            "eml_files_filter": "EML-sähköpostiviestit",
            "eml_file_filter": "EML-sähköpostiviesti",
            "all_supported_filter": "Kaikki tuetut",
            "phone_backup_filter": "Puhelimen varmuuskopio",
            "ods_filter": "LibreOffice Calc",
            "xlsx_filter": "Excel-työkirja",
            "open_document_filter": "OpenDocument Spreadsheet",
            "xml_filter": "XML-tiedosto",
            "json_filter": "JSON-tietokanta",
            "python_filter": "Python-lista",
            "text_db_filter": "Tekstitietokanta (|-erotin)",
            "csv_filter": "CSV-tiedosto",
            "vcard3_filter": "vCard 3.0 -yhteystiedot",
            "vcard4_filter": "vCard 4.0 -yhteystiedot",
            "vcard_filter": "vCard-yhteystiedot",
            "json_save_filter": "JSON-tietokanta",
            "xml_save_filter": "XML-tietokanta",
            "csv_semicolon_filter": "CSV-tiedosto (puolipiste)",
            "vcard_saved": "Haetut tiedot ({count} riviä) tallennettu:\n{path}",
            "address_home": "Koti",
            "address_work": "Työ",
            "address_other": "Muu",
            "street": "Katuosoite:",
            "city": "Kaupunki:",
            "state": "Maakunta / Osavaltio:",
            "postal_code": "Postinumero:",
            "country": "Maa:",
            "address_item": "Osoite {number}",
            "email_item": "Sähköposti {number}",
            "edit_column_title": "Muokkaa: {column}",
            "email_other": "Muu",
            "email_home": "Koti",
            "email_work": "Työ",
            "all_contacts_file_filter": "vCard-yhteystiedot",
        }

    @staticmethod
    def _english_texts():
        """Palauttaa kaikki englanninkieliset käyttöliittymätekstit."""
        return {
            "window_title": "ODS Cell Viewer & Editor",
            "add_file": "Add file",
            "new_table": "New table",
            "new_table_column": "Column 1",
            "new_table_created": "New empty table created.",
            "clear_all_tables": "Clear all",
            "clear_all_tables_title": "Clear all tables",
            "clear_all_tables_confirm": "Clear all open tables from the app? Source files will not be deleted.",
            "clear_all_tables_done": "All open tables cleared.",
            "save_changes": "Save changes",
            "toggle_orientation": "Transpose rows/columns",
            "remove_duplicates": "Remove duplicates",
            "search": "Search:",
            "eml": "EML:",
            "open_eml": "Open EML",
            "open_all_eml": "Add all EML",
            "save_eml": "Save EML",
            "save_all_eml": "Save all EML",
            "table": "Table:",
            "first_row_header": "First row is header",
            "row": "Row",
            "tip": "Tip: Drop a file here. Double-click a cell to edit.",
            "confirm_delete": "Confirm deletion",
            "delete_selected_row": "Delete the selected row from this table only?",
            "row_deleted": "Row deleted from the table.",
            "copy_row_to_table": "Copy row to table",
            "row_copied_to_table": "Row copied to table: {table}",
            "save": "Save",
            "cancel": "Cancel",
            "save_all": "Save all",
            "new": "+ New",
            "remove": "Remove",
            "attention": "Notice",
            "no_data": "No data to save.",
            "error": "Error",
            "done": "Done",
            "no_table": "No table",
            "create_table_first": "Open or create a table first.",
            "column_selected": "Selected column:",
            "copied_values": "Copied {count} values from column '{column}'.",
            "no_duplicates": "There are no duplicate rows.",
            "remove_duplicates_confirm": "Remove {count} duplicate rows from the active table?",
            "duplicates_removed": "Removed {count} duplicate rows.",
            "new_column_title": "New column",
            "new_column_prompt": "Enter the new column name:",
            "column_exists": "Column '{column}' already exists.",
            "column_added_at": "Added column '{column}' next to '{at_column}'.",
            "column_added_start": "Added column '{column}' at the start of the table.",
            "row_added": "Added an empty row; the selected row moved down.",
            "drop_error_title": "Could not open dropped file",
            "unsupported_drop_title": "Unsupported file",
            "unsupported_drop_message": "These files were skipped:",
            "drop_drag_unavailable": "File drag and drop is unavailable",
            "no_eml_files": "No EML files",
            "no_eml_files_message": "No .eml files found in this folder or its subfolders:",
            "select_eml_table": "Select EML table",
            "open_eml_and_select": "Open EML files and select the EML messages sheet.",
            "open_eml_and_select_row": "Open EML messages first, then select a row.",
            "no_selected_eml": "No EML record selected",
            "select_eml_column": "Select an EML file column in the table.",
            "select_eml_row": "Select an EML record row.",
            "eml_open_title": "Open EML messages",
            "eml_open_all_title": "Select a folder whose EML files will be added",
            "eml_save_title": "Save edited EML file",
            "save_eml_dir_title": "Select a folder for saving EML files",
            "attachment_folder_name_title": "Attachment folder name",
            "attachment_folder_name_prompt": "Enter the folder name for saved attachments:",
            "attachment_folder_name_default": "_attachments",
            "attachment_folder_name_invalid": "Invalid folder name. Using the default '_liitteet'.",
            "eml_record_number_title": "EML record name",
            "eml_record_number_prompt": "Remove the sequence number at the start of the EML record name (e.g. 01_)?",
            "no_eml_rows": "No EML rows",
            "open_eml_first": "Open EML files into the EML table first.",
            "eml_attachment_missing_title": "Attachment not found",
            "eml_attachment_missing": "The attachment could not be found at its saved location.",
            "eml_attachment_not_found": "Attachment not found:",
            "eml_attachment_open_error": "Could not open attachment",
            "show_in_explorer": "Show in File Explorer:",
            "eml_body_editor_title": "Edit EML body:",
            "new_empty_eml": "Added and selected an empty EML record.",
            "existing_file": "File already exists",
            "existing_file_message": "Choose a new filename. The original file was not overwritten.",
            "add_row_here": "Insert row here",
            "delete_row": "Delete row from table only",
            "delete_column_confirm": "Are you sure you want to delete column '{column}'?",
            "delete_column_title": "Confirm deletion",
            "search_active_title": "Search is active",
            "save_searched_title": "Save search results",
            "unknown_extension": "Unknown file extension.",
            "save_failed": "Could not save:",
            "save_done": "Saved {count} sheets ({rows} rows) to:",
            "attachment_folder": "Opening attachment folder:",
            "attachment_folder_explorer": "Opening attachment folder in File Explorer:",
            "attachment_shown": "Show attachment in File Explorer:",
            "open_table_title": "Select spreadsheet file",
            "add_address": "+ Add new",
            "add_email": "+ Add email",
            "eml_body_missing_title": "EML body not found",
            "eml_body_missing_message": "The selected EML table has no Content column.",
            "attachment_open_failed_title": "Could not open attachment",
            "attachment_missing_title": "Attachment not found",
            "attachment_missing_message": "The attachment could not be found at its saved location.",
            "attachment_not_found_message": "Attachment not found:",
            "eml_open_failed_title": "Could not open EML files",
            "file_open_failed_title": "Could not open file",
            "save_failed_title": "Could not save",
            "show_attachment_in_explorer": "Show in File Explorer:",
            "open_attachment": "Open attachment:",
            "drop_files_available_error": "File drag and drop is unavailable",
            "unsupported_file_title": "Unsupported file",
            "unsupported_file_message": "These files were skipped:",
            "drop_open_failed_title": "Could not open dropped file",
            "file_exists_title": "File already exists",
            "file_exists_message": "Choose a new filename. The original file was not overwritten.",
            "eml_save_failed_title": "Could not save EML file",
            "some_eml_failed_title": "Some EML files could not be opened",
            "no_eml_rows_title": "No EML rows",
            "no_eml_rows_message": "Open EML files into the EML table first.",
            "files_exist_title": "Files already exist",
            "batch_save_failed_title": "Batch save completed with errors",
            "save_complete_title": "Save complete",
            "language": "Language:",
            "language_fi": "Suomi",
            "language_en": "English",
            "status_row_added": "Added an empty row; the selected row moved down.",
            "status_new_eml": "Added and selected an empty EML record.",
            "dialog_address_title": "Edit addresses (Home and Work)",
            "dialog_email_title": "Edit email addresses",
            "vcard_version_title": "vCard version",
            "vcard_version_prompt": "Save as vCard 4.0?\n(No = vCard 3.0)",
            "column_sort_asc": "Sort A-Z: '{column}'",
            "column_sort_desc": "Sort Z-A: '{column}'",
            "date_sort_asc": "Date order: oldest first",
            "date_sort_desc": "Date order: newest first",
            "date_sort_no_values": "The column has no recognizable dates.",
            "date_sort_invalid_one": "{count} value was not recognized as a date and was moved to the end.",
            "date_sort_invalid_many": "{count} values were not recognized as dates and were moved to the end.",
            "column_insert": "Insert column at '{column}'",
            "column_delete": "Delete column '{column}'",
            "drop_error_title": "Could not open dropped file",
            "drop_unavailable_title": "File drag and drop is unavailable",
            "unsupported_files_title": "Unsupported file",
            "unsupported_files_message": "These files were skipped:",
            "drop_open_error_title": "Could not open dropped file",
            "no_eml_files_title": "No EML files",
            "no_eml_files_message": "No .eml files found in this folder or its subfolders:",
            "select_eml_record_title": "No EML record selected",
            "select_eml_row_message": "Select an EML record row.",
            "select_eml_first_message": "Open EML messages first, then select a row.",
            "select_eml_column_message": "Select an EML file column in the table.",
            "files_exist_message": "Saving stopped. Choose another folder or remove these files:",
            "save_filtered_eml": "Save only the matching EML records ({count} / {total})?",
            "save_filtered_rows": "Save only the matching rows ({count} / {total})?",
            "save_other_sheets_warning": "Only search results from this sheet will be saved; other sheets will not be included.\nContinue?",
            "save_sheets_done": "Saved {count} sheets ({rows} rows) to:\n{path}",
            "save_rows_done": "Saved search results ({count} rows) to:\n{path}",
            "eml_save_complete": "Saved {count} EML files to:\n{folder}",
            "eml_batch_result": "Saved: {saved} / {total}\nSkipped because the file already existed: {skipped}\nErrors: {failed}\n\n{errors}",
            "eml_batch_saving": "Saving EML files: {processed} / {total}",
            "eml_batch_reading": "Reading EML files: {processed} / {total}",
            "eml_folder_exists": "Saving stopped. Choose another folder or remove these files:",
            "vcard_version_title": "vCard version",
            "vcard_version_prompt": "Save as vCard 4.0?\n(No = vCard 3.0)",
            "all_files_filter": "All files",
            "eml_files_filter": "EML messages",
            "eml_file_filter": "EML message",
            "all_supported_filter": "All supported files",
            "phone_backup_filter": "Phone backup",
            "ods_filter": "LibreOffice Calc",
            "xlsx_filter": "Excel workbook",
            "open_document_filter": "OpenDocument spreadsheet",
            "xml_filter": "XML file",
            "json_filter": "JSON database",
            "python_filter": "Python list",
            "text_db_filter": "Text database (| delimiter)",
            "csv_filter": "CSV file",
            "vcard3_filter": "vCard 3.0 contacts",
            "vcard4_filter": "vCard 4.0 contacts",
            "vcard_filter": "vCard contacts",
            "json_save_filter": "JSON database",
            "xml_save_filter": "XML database",
            "csv_semicolon_filter": "CSV file (semicolon)",
            "vcard_saved": "Saved search results ({count} rows) to:\n{path}",
            "address_home": "Home",
            "address_work": "Work",
            "address_other": "Other",
            "street": "Street:",
            "city": "City:",
            "state": "State / Province:",
            "postal_code": "Postal code:",
            "country": "Country:",
            "address_item": "Address {number}",
            "email_item": "Email {number}",
            "edit_column_title": "Edit: {column}",
            "email_other": "Other",
            "email_home": "Home",
            "email_work": "Work",
            "all_contacts_file_filter": "vCard contacts",
        }

    @staticmethod
    def _visible_texts(language="fi"):
        """Palauttaa käyttöliittymätekstit valitulla kielellä."""
        if language == "en":
            return ODSViewerApp._english_texts()
        return ODSViewerApp._finnish_texts()

    def __init__(self, root):
        self.root = root
        self.language = "fi"
        self.text = self._visible_texts(self.language)
        self.root.title(self.text["window_title"])
        self.root.geometry("950x550")
        
        self.sheets = {}           # UUSI: Tallentaa kaikki välilehdet {nimi: DataFrame}
        self._sheet_column_widths = {}
        self.current_sheet = None  # UUSI: Aktiivisen välilehden nimi
        self.df = pd.DataFrame()
        self.file_path = None
        self._new_table_placeholders = {}
        self.grid_lines = []
        self.row_height = 26
        self.selected_column = None
        self._eml_orientation_transposed = False
        self._transposed_sheets = set()
        self._eml_bodies_by_record = {}
        self._drop_windows = []
        self._drop_callback = None

        self._setup_styles()
        self._create_widgets()
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self.root.update_idletasks()
        self._enable_file_drop()


    def _setup_styles(self):
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        default_font = ("Segoe UI", 10)
        bold_font = ("Segoe UI", 10, "bold")

        style.configure(".", font=default_font)
        style.configure("TButton", padding=(10, 5))

        style.configure(
            "Treeview",
            rowheight=self.row_height,
            font=default_font,
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground="#000000",
            bordercolor="#d3d3d3",
            borderwidth=1,
            relief="solid"
        )
        style.layout("Treeview.Item", [
            ("Treeitem.padding", {
                "sticky": "nswe",
                "children": [
                    ("Treeitem.indicator", {"side": "left", "sticky": ""}),
                    ("Treeitem.image", {"side": "left", "sticky": ""}),
                    ("Treeitem.text", {"side": "left", "sticky": ""}),
                ]
            })
        ])
        style.configure(
            "Treeview.Heading",
            font=bold_font,
            padding=(5, 5),
            background="#91b4e3",
            foreground="#000000",
            borderwidth=1,
            relief="solid"
        )
        style.map(
            "Treeview",
            background=[("selected", "#0078d7")],
            foreground=[("selected", "#ffffff")]
        )

    def _on_sheet_changed(self, _event=None):
        new_sheet = self.sheet_var.get()
        if not new_sheet or new_sheet not in self.sheets:
            return
        
        # Tallennetaan nykyisen välilehden muokkaukset muistiin ennen vaihtoa
        if self.current_sheet and self.current_sheet in self.sheets:
            self._capture_sheet_column_widths()
            self.sheets[self.current_sheet] = self.df
            if self.current_sheet == "EML viestit":
                self._sync_eml_body_registry()

        self.current_sheet = new_sheet
        self.df = self.sheets[new_sheet]
        if new_sheet == "EML viestit":
            self._eml_orientation_transposed = (
                "EML viestit" in getattr(self, "_transposed_sheets", set())
            )
            self._normalize_eml_record_names()
        self.search_var.set("")
        self.populate_tree(self.df)

    def create_new_table(self):
        if self.current_sheet and self.current_sheet in self.sheets:
            self._capture_sheet_column_widths()
            self.sheets[self.current_sheet] = self.df
            if self.current_sheet == "EML viestit":
                self._sync_eml_body_registry()

        column_dimensions = dict(
            self._sheet_column_widths.get(self.current_sheet, {})
        )
        base_name = self.text["new_table"]
        sheet_name = base_name
        suffix = 2
        while sheet_name in self.sheets:
            sheet_name = f"{base_name} {suffix}"
            suffix += 1

        columns = list(self.df.columns)
        if not columns:
            columns = [self.text["new_table_column"]]

        self.df = pd.DataFrame(
            [[""] * len(columns)],
            columns=columns,
        )
        self.sheets[sheet_name] = self.df
        self._sheet_column_widths[sheet_name] = dict(column_dimensions)
        self._new_table_placeholders[sheet_name] = tuple(
            str(column) for column in columns
        )
        self.current_sheet = sheet_name
        self.file_path = None
        sheet_names = list(self.sheets)
        self.sheet_combo.configure(
            values=sheet_names,
            state="readonly" if len(sheet_names) > 1 else "disabled",
        )
        self.sheet_var.set(sheet_name)
        self._eml_orientation_transposed = False
        self.search_var.set("")
        self.populate_tree(self.df)
        for column in columns:
            dimensions = column_dimensions.get(str(column))
            if dimensions is not None:
                self.tree.column(
                    column,
                    width=dimensions[0],
                    minwidth=dimensions[1],
                )
        self._update_grid_lines()
        self.status_var.set(self.text["new_table_created"])

    def _is_empty_new_table(self, sheet_name=None, dataframe=None):
        sheet_name = self.current_sheet if sheet_name is None else sheet_name
        if dataframe is None:
            dataframe = (
                self.df
                if sheet_name == self.current_sheet
                else self.sheets.get(sheet_name)
            )
        columns = self._new_table_placeholders.get(sheet_name)
        if (
            columns is None
            or sheet_name not in self.sheets
            or dataframe is None
            or len(dataframe.index) != 1
            or tuple(str(column) for column in dataframe.columns) != columns
        ):
            return False

        return all(
            bool(pd.isna(value)) or not str(value).strip()
            for value in dataframe.iloc[0]
        )

    def _unique_sheet_name(self, name):
        base_name = str(name)
        unique_name = base_name
        suffix = 2
        while unique_name in self.sheets:
            unique_name = (
                f"{base_name}_uusi"
                if suffix == 2
                else f"{base_name}_uusi{suffix}"
            )
            suffix += 1
        return unique_name

    def _update_table_buttons(self):
        if hasattr(self, "new_table_button"):
            self.new_table_button.configure(state=tk.NORMAL)
        if hasattr(self, "clear_tables_button"):
            self.clear_tables_button.configure(
                state=tk.NORMAL if self.sheets else tk.DISABLED
            )

    def _sync_eml_body_registry(self):
        if getattr(self, "current_sheet", None) != "EML viestit":
            return

        if getattr(self, "_eml_orientation_transposed", False):
            if "Sisältö" not in self.df.index:
                return
            for record_name in self.df.columns:
                if record_name == "EML tietue":
                    continue
                body = str(self.df.at["Sisältö", record_name] or "")
                record_label = str(
                    self.df.at["EML tietue", record_name]
                    if "EML tietue" in self.df.index
                    else record_name
                )
                key = record_label or str(record_name)
                self._eml_bodies_by_record[key] = body
            return

        if "Sisältö" not in self.df.columns:
            return
        for _index, row in self.df.iterrows():
            record_name = str(row.get("EML tietue", "") or "")
            body = str(row.get("Sisältö", "") or "")
            if record_name:
                self._eml_bodies_by_record[record_name] = body

    def _restore_eml_bodies_after_orientation_change(self):
        if getattr(self, "_eml_orientation_transposed", False):
            if "Sisältö" not in self.df.index:
                return
            for record_name in self.df.columns:
                record_label = str(
                    self.df.at["EML tietue", record_name]
                    if "EML tietue" in self.df.index
                    else record_name
                )
                if record_label in self._eml_bodies_by_record:
                    self.df.at["Sisältö", record_name] = (
                        self._eml_bodies_by_record[record_label]
                    )
        else:
            if "Sisältö" not in self.df.columns:
                return
            for index, row in self.df.iterrows():
                record_name = str(row.get("EML tietue", "") or "")
                if record_name in self._eml_bodies_by_record:
                    self.df.at[index, "Sisältö"] = (
                        self._eml_bodies_by_record[record_name]
                    )

        self.sheets["EML viestit"] = self.df

    def toggle_all_table_orientation(self):
        if not getattr(self, "sheets", None):
            messagebox.showinfo(
                self.text["no_table"],
                self.text["create_table_first"],
                parent=self.root,
            )
            return

        if self.current_sheet and self.current_sheet in self.sheets:
            self._capture_sheet_column_widths()
            self.sheets[self.current_sheet] = self.df

        if self.current_sheet == "EML viestit":
            self._sync_eml_body_registry()

        changed_count = 0
        for sheet_name, sheet_df in list(self.sheets.items()):
            if sheet_df is None or sheet_df.empty:
                continue
            transposed_df = sheet_df.T.copy().astype(object)
            transposed_df.columns = [
                str(column_name)
                for column_name in transposed_df.columns
            ]
            transposed_df.index = [
                str(index_name)
                for index_name in transposed_df.index
            ]
            if sheet_name == "EML viestit":
                eml_record_column = "EML tietue"
                if eml_record_column in transposed_df.index:
                    transposed_df = transposed_df.copy()
            self.sheets[sheet_name] = transposed_df
            changed_count += 1

            if sheet_name in self._transposed_sheets:
                self._transposed_sheets.remove(sheet_name)
            else:
                self._transposed_sheets.add(sheet_name)

        if changed_count:
            self._sheet_column_widths.clear()
            self.df = self.sheets.get(self.current_sheet, pd.DataFrame())
            if self.current_sheet == "EML viestit":
                self._eml_orientation_transposed = (
                    "EML viestit" in self._transposed_sheets
                )
                if not self._eml_orientation_transposed:
                    self.df = self.df.reset_index(drop=True)
                self._restore_eml_bodies_after_orientation_change()
            self.selected_column = None
            self.search_var.set("")
            self.populate_tree(self.df)
            if hasattr(self, "status_var"):
                mode = "palautettu" if not self._transposed_sheets else "vaihdettu"
                self.status_var.set(
                    f"Rivit ja sarakkeet {mode} kaikissa taulukoissa "
                    f"({changed_count} taulukkoa)."
                )

    def _prevent_rownum_resize(self, event):
        """Estää rivinumerosarakkeen (#0) reunan raahaamisen."""
        if self.tree.identify_region(event.x, event.y) == "separator":
            if self.tree.identify_column(event.x) == "#0":
                return "break"

    def on_left_click(self, event):
        """Valitsee sarakkeen vasemmalla hiiren painikkeella."""
        region = self.tree.identify_region(event.x, event.y)
        if region not in ("heading", "cell"):
            self._prevent_rownum_resize(event)
            return

        col_id = self.tree.identify_column(event.x)
        if col_id == "#0" or not col_id:
            self.selected_column = None
            self._highlight_selected_column()
            for column_name in self.tree["columns"]:
                self.tree.heading(column_name, text=str(column_name).replace("▶ ", "", 1))
            self._prevent_rownum_resize(event)
            return

        col_idx = int(col_id.replace("#", "")) - 1
        if 0 <= col_idx < len(self.tree["columns"]):
            col_name = str(self.tree["columns"][col_idx])
            self.selected_column = col_name

            # Sarakkeen valinta ei saa olla sekalainen rivivalinnan kanssa.
            for item_id in self.tree.selection():
                self.tree.selection_remove(item_id)

            for column_name in self.tree["columns"]:
                display_text = f"▶ {column_name}" if column_name == col_name else str(column_name)
                self.tree.heading(
                    column_name,
                    text=display_text,
                )

            self._highlight_selected_column()

            self.status_var.set(f"{self.text['column_selected']} {col_name}")

    def _highlight_selected_column(self):
        """Korostaa valitun sisältösarakkeen reunat, ei koko riviä."""
        col_name = getattr(self, "selected_column", None)
        for item_id in self.tree.get_children():
            tags = list(self.tree.item(item_id, "tags"))
            tags = [tag for tag in tags if tag != "selected_column"]
            self.tree.item(item_id, tags=tuple(tags))

        if col_name and col_name not in self.tree["columns"]:
            self.selected_column = None

        self._update_grid_lines()

    def _scroll_selected_column_into_view(self):
        col_name = getattr(self, "selected_column", None)
        columns = list(self.tree["columns"])
        if not col_name or col_name not in columns:
            return

        col_index = columns.index(col_name)
        total_width = sum(self.tree.column(col, "width") for col in columns)
        column_start = sum(
            self.tree.column(col, "width")
            for col in columns[:col_index]
        )
        column_width = self.tree.column(col_name, "width")
        tree_width = self.tree.winfo_width()
        max_scroll_width = max(total_width - tree_width, 1)

        target = column_start - max((tree_width - column_width) * 0.5, 0)
        self.tree.xview_moveto(max(0, min(target / max_scroll_width, 1)))

    def copy_selected_column(self, _event=None):
        """Kopioi valitun sisaltosarakkeen näkyvat arvot."""
        col_name = getattr(self, "selected_column", None)
        if not col_name or col_name not in self.tree["columns"]:
            return

        items = self.tree.selection()
        if not items:
            items = list(self.tree.get_children())

        values = [
            str(self.tree.set(item_id, col_name))
            for item_id in items
        ]
        if values:
            self.root.clipboard_clear()
            self.root.clipboard_append("\n".join(values))
            self.status_var.set(
                self.text["copied_values"].format(
                    count=len(values),
                    column=col_name,
                )
            )

    def _get_row_number_width(self):
        """Palauttaa rivinumerosarakkeen leveyden otsakkeen tekstikoon mukaan."""
        style = ttk.Style(self.root)
        font_spec = style.lookup("Treeview.Heading", "font")
        try:
            heading_font = tkfont.Font(font=font_spec) if font_spec else tkfont.nametofont("TkHeadingFont")
        except tk.TclError:
            heading_font = tkfont.Font(family="Segoe UI", size=10, weight="bold")

        padding = 20
        row_label = getattr(self, "text", {}).get("row", "Rivi")
        return max(55, heading_font.measure(row_label) + padding)

    def _measure_column_dimensions(
        self,
        col_name,
        data=None,
        sheet_name=None,
        min_width=80,
        max_width=None,
    ):
        font = tkfont.Font(family="Segoe UI", size=10)
        sheet_name = self.current_sheet if sheet_name is None else sheet_name
        if sheet_name == "EML viestit":
            min_width = 70
            max_width = 120
        measured_width = font.measure(str(col_name)) + 25

        source = data if data is not None else self.df
        anchor = tk.W
        if col_name in source.columns:
            values = source[col_name].head(100)
            for value in values:
                measured_width = max(measured_width, font.measure(str(value)) + 25)

            non_empty = [value for value in values.tolist() if str(value).strip() not in ("", "nan", "None")]
            if non_empty:
                try:
                    for value in non_empty:
                        float(str(value).replace(",", ".").replace(" ", ""))
                    anchor = tk.E
                except (TypeError, ValueError):
                    unique_texts = {str(value).strip().lower() for value in non_empty}
                    if unique_texts.issubset({"true", "false", "yes", "no", "kylla", "ei", "1", "0"}):
                        anchor = tk.CENTER

        measured_width = max(min_width, measured_width if max_width is None else min(measured_width, max_width))
        return measured_width, min_width, anchor

    def _fit_column_width(self, col_name, data=None, min_width=80, max_width=None):
        """Laskee sarakkeen leveyden otsikon ja näkyvän sisällön perusteella."""
        measured_width, min_width, anchor = self._measure_column_dimensions(
            col_name,
            data=data,
            min_width=min_width,
            max_width=max_width,
        )
        self.tree.column(col_name, width=measured_width, minwidth=min_width, anchor=anchor, stretch=False)
        return measured_width

    def _capture_sheet_column_widths(self):
        if (
            self.current_sheet not in self.sheets
            or not hasattr(self, "tree")
        ):
            return

        self._sheet_column_widths[self.current_sheet] = {
            str(column): (
                self.tree.column(column, "width"),
                self.tree.column(column, "minwidth"),
            )
            for column in self.tree["columns"]
        }

    def _apply_sheet_column_widths(self):
        if self.current_sheet not in self.sheets:
            return

        dimensions = self._sheet_column_widths.get(self.current_sheet, {})
        for column in self.tree["columns"]:
            saved_dimensions = dimensions.get(str(column))
            if saved_dimensions is not None:
                self.tree.column(
                    column,
                    width=saved_dimensions[0],
                    minwidth=saved_dimensions[1],
                )
        self._capture_sheet_column_widths()

    def fit_all_column_widths(self, data=None):
        """Korjaa kaikkien sarakkeiden leveydet samassa algoritmissa."""
        for col_name in self.tree["columns"]:
            self._fit_column_width(col_name, data=data)

    def _create_widgets(self):
   
        # Asetetaan ikkunalle järkevä minimikoko
        self.root.minsize(850, 500)

        # 1. YLÄRIVI: Tiedostonhallinta (vasen) ja Haku (oikea)
        row1_frame = ttk.Frame(self.root)
        row1_frame.pack(fill=tk.X, padx=12, pady=(12, 6))

        ttk.Button(
            row1_frame,
            text=self.text["add_file"],
            command=lambda: self.open_file(append=True)
        ).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        ttk.Button(row1_frame, text=self.text["save_changes"], command=self.save_file).pack(
            side=tk.LEFT, padx=(0, 15), anchor=tk.CENTER
        )
        ttk.Button(
            row1_frame,
            text=self.text["toggle_orientation"],
            command=self.toggle_all_table_orientation,
        ).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        ttk.Button(row1_frame, text=self.text["remove_duplicates"], command=self.remove_duplicates).pack(
            side=tk.LEFT, padx=(0, 15), anchor=tk.CENTER
        )
        # Hakukenttä ankkuroituu siististi oikeaan reunaan ja keskelle pystysuunnassa
        search_frame = ttk.Frame(row1_frame)
        search_frame.pack(side=tk.RIGHT, anchor=tk.CENTER)
        
        ttk.Label(search_frame, text=self.text["search"]).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self.filter_data)
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=25)
        search_entry.pack(side=tk.LEFT, anchor=tk.CENTER, ipady=2)

        eml_row_frame = ttk.Frame(self.root)
        eml_row_frame.pack(fill=tk.X, padx=12, pady=(0, 6))
        ttk.Label(eml_row_frame, text=self.text["eml"]).pack(
            side=tk.LEFT, padx=(0, 8), anchor=tk.CENTER
        )
        ttk.Button(
            eml_row_frame,
            text=self.text["open_eml"],
            command=self.open_eml_files
        ).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        ttk.Button(
            eml_row_frame,
            text=self.text["open_all_eml"],
            command=self.open_all_eml_files
        ).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        ttk.Button(
            eml_row_frame,
            text=self.text["save_eml"],
            command=self.save_selected_as_eml
        ).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        ttk.Button(
            eml_row_frame,
            text=self.text["save_all_eml"],
            command=self.save_all_as_eml
        ).pack(side=tk.LEFT, padx=(0, 15), anchor=tk.CENTER)

        # 2. TOINEN RIVI: Taulukon valinta ja yhdistämisasetukset
        row2_frame = ttk.Frame(self.root)
        row2_frame.pack(fill=tk.X, padx=12, pady=(4, 10))

        ttk.Label(row2_frame, text=self.text["table"]).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        self.sheet_var = tk.StringVar()
        self.sheet_combo = ttk.Combobox(row2_frame, textvariable=self.sheet_var, state="disabled", width=20)
        self.sheet_combo.pack(side=tk.LEFT, padx=(0, 12), anchor=tk.CENTER, ipady=1)
        self.sheet_combo.bind("<<ComboboxSelected>>", self._on_sheet_changed)
        self.new_table_button = ttk.Button(
            row2_frame,
            text=self.text["new_table"],
            command=self.create_new_table,
        )
        self.new_table_button.pack(side=tk.LEFT, padx=(0, 12), anchor=tk.CENTER)
        self.clear_tables_button = ttk.Button(
            row2_frame,
            text=self.text["clear_all_tables"],
            command=self.clear_all_tables,
        )
        self.clear_tables_button.pack(side=tk.LEFT, padx=(0, 12), anchor=tk.CENTER)
        self._update_table_buttons()

        ttk.Separator(row2_frame, orient=tk.VERTICAL).pack(
            side=tk.LEFT, fill=tk.Y, padx=10, pady=2, anchor=tk.CENTER
        )

        self.has_header_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            row2_frame,
            text=self.text["first_row_header"],
            variable=self.has_header_var,
            command=self._reload_current_file
        ).pack(side=tk.LEFT, anchor=tk.CENTER)

        ttk.Label(row2_frame, text=self.text["language"]).pack(
            side=tk.LEFT,
            padx=(16, 5),
            anchor=tk.CENTER,
        )
        self.language_var = tk.StringVar(
            value=self.text[f"language_{self.language}"]
        )
        language_selector = ttk.Combobox(
            row2_frame,
            textvariable=self.language_var,
            values=[
                self.text["language_fi"],
                self.text["language_en"],
            ],
            state="readonly",
            width=10,
        )
        language_selector.pack(side=tk.LEFT, anchor=tk.CENTER)
        language_selector.bind(
            "<<ComboboxSelected>>",
            self._on_language_selected,
        )

        # 3. TAULUKKONÄKYMÄ JA VIERITYSPALKIT
        table_frame = ttk.Frame(self.root)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=4)

        
        self.tree = ttk.Treeview(table_frame, show="tree headings", selectmode="extended")
        self.tree.heading("#0", text=self.text["row"], anchor=tk.CENTER)
        self.tree.column(
            "#0",
            width=self._get_row_number_width(),
            minwidth=self._get_row_number_width(),
            stretch=False,
            anchor=tk.CENTER,
        )



        v_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        h_scroll = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self._on_xscroll)
        self.tree.bind("<Button-1>", self.on_left_click)
        self.tree.bind("<Control-c>", self.copy_selected_column)
        self.tree.configure(
            yscrollcommand=v_scroll.set,
            xscrollcommand=lambda first, last: (h_scroll.set(first, last), self._update_grid_lines())
        )

        self.tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        # Tapahtumakuuntelijat (mukana myös macOS-tuki oikealle klikkaukselle)
        self.tree.bind("<Configure>", lambda _: self._update_grid_lines())
        self.tree.bind("<B1-Motion>", lambda _: self._update_grid_lines())
        self.tree.bind("<ButtonRelease-1>", lambda _: self.root.after(10, self._update_grid_lines))
        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<Button-3>", self.on_right_click)
        self.tree.bind("<Button-2>", self.on_right_click)

        # 4. ALAREUNAN TILAPALKKI
        status_frame = ttk.Frame(self.root)
        status_frame.pack(fill=tk.X, padx=12, pady=(4, 10))

        ttk.Label(
            status_frame, 
            text=self.text["tip"],
            foreground="#555555",
            font=("Segoe UI", 9)
        ).pack(side=tk.LEFT, anchor=tk.CENTER)

        self.status_var = tk.StringVar(value="")
        ttk.Label(
            status_frame,
            textvariable=self.status_var,
            foreground="#333333",
            font=("Segoe UI", 9, "bold")
        ).pack(side=tk.RIGHT, anchor=tk.CENTER)

    def _on_language_selected(self, _event=None):
        language_labels = {
            self.text["language_fi"]: "fi",
            self.text["language_en"]: "en",
        }
        selected_language = language_labels.get(self.language_var.get())
        if not selected_language or selected_language == self.language:
            return

        search_text = self.search_var.get()
        has_header = self.has_header_var.get()
        if self.current_sheet and self.current_sheet in self.sheets:
            self._capture_sheet_column_widths()
            self.sheets[self.current_sheet] = self.df
            if self.current_sheet == "EML viestit":
                self._sync_eml_body_registry()

        self._disable_file_drop()
        for child in self.root.winfo_children():
            child.destroy()

        self.language = selected_language
        self.text = self._visible_texts(self.language)
        self.root.title(self.text["window_title"])
        self._create_widgets()

        if self.current_sheet and self.current_sheet in self.sheets:
            self.df = self.sheets[self.current_sheet]
            self.sheet_combo.configure(
                values=list(self.sheets),
                state="readonly",
            )
            self.sheet_var.set(self.current_sheet)
            self.populate_tree(self.df)
        self.has_header_var.set(has_header)
        self.search_var.set(search_text)
        self.status_var.set("")
        self._enable_file_drop()

    def _update_row_numbers(self):
        """Päivittää juoksevat rivinumerot säilyttäen sarakkeen kiinteän leveyden."""
        children = self.tree.get_children()

        for idx, row_id in enumerate(children, start=1):
            self.tree.item(row_id, text=str(idx))

        row_number_width = self._get_row_number_width()
        self.tree.column("#0", width=row_number_width, minwidth=row_number_width, stretch=False)
        self.tree.heading("#0", text=self.text["row"], anchor=tk.CENTER)

    def clear_table(self):
        """Tyhjentää taulukkonäkymän säilyttäen sovelluksen nykyisen tilan."""
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = ()
        self.tree.heading("#0", text=self.text["row"], anchor=tk.CENTER)
        self.tree.column(
            "#0",
            width=self._get_row_number_width(),
            minwidth=self._get_row_number_width(),
            stretch=False,
            anchor=tk.CENTER,
        )
        for line in getattr(self, "grid_lines", []):
            line.destroy()
        self.grid_lines.clear()
        self.status_var.set("")

    def clear_all_tables(self):
        if not self.sheets:
            return

        if not messagebox.askyesno(
            self.text["clear_all_tables_title"],
            self.text["clear_all_tables_confirm"],
            parent=self.root,
        ):
            return

        self.sheets.clear()
        self._sheet_column_widths.clear()
        self.current_sheet = None
        self.df = pd.DataFrame()
        self.file_path = None
        self._new_table_placeholders.clear()
        self._eml_orientation_transposed = False
        self._transposed_sheets.clear()
        self._eml_bodies_by_record.clear()
        self.selected_column = None
        if hasattr(self, "filtered_df"):
            self.filtered_df = None
        self.sheet_var.set("")
        self.sheet_combo.configure(values=(), state="disabled")
        self.search_var.set("")
        self.clear_table()
        self._update_table_buttons()
        self.status_var.set(self.text["clear_all_tables_done"])

    def _sort_by_column(self, col_name, descending=None):
        """Lajittelee aktiivisen taulukon sarakkeen mukaan ja päivittää näkymän."""
        if col_name not in self.df.columns:
            return

        sort_direction = getattr(self, "_sort_direction", {})
        if descending is None:
            descending = not sort_direction.get(col_name, False)
        sort_direction[col_name] = descending
        self._sort_direction = sort_direction

        try:
            sorted_df = self.df.sort_values(
                by=col_name,
                ascending=not descending,
                kind="stable",
                na_position="last"
            )
        except (TypeError, ValueError):
            sorted_df = self.df.assign(
                _sort_key=self.df[col_name].astype(str).str.lower()
            ).sort_values("_sort_key", ascending=not descending, kind="stable").drop(columns="_sort_key")

        self.df = sorted_df
        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df
        self.filter_data()

    def _sort_by_date_column(self, col_name, descending=False):
        if col_name not in self.df.columns:
            return

        def parse_date(value):
            if pd.isna(value) or not str(value).strip():
                return pd.NaT
            if pd.api.types.is_number(value) and not isinstance(value, bool):
                return pd.to_datetime(
                    value,
                    unit="D",
                    origin="1899-12-30",
                    errors="coerce",
                    utc=True,
                )
            return pd.to_datetime(
                str(value).strip(),
                errors="coerce",
                dayfirst=True,
                utc=True,
            )

        parsed_dates = self.df[col_name].map(parse_date)
        valid_count = int(parsed_dates.notna().sum())
        if valid_count == 0:
            messagebox.showwarning(
                self.text["attention"],
                self.text["date_sort_no_values"],
                parent=self.root,
            )
            return

        row_positions = parsed_dates.reset_index(drop=True).sort_values(
            ascending=not descending,
            kind="stable",
            na_position="last",
        ).index
        self.df = self.df.iloc[row_positions].copy()
        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df
        self.filter_data()

        invalid_count = len(parsed_dates) - valid_count
        if invalid_count and hasattr(self, "status_var"):
            message_key = (
                "date_sort_invalid_one"
                if invalid_count == 1
                else "date_sort_invalid_many"
            )
            self.status_var.set(
                self.text[message_key].format(
                    count=invalid_count
                )
            )

    def _on_yscroll(self, *args):
        self.tree.yview(*args)
        self._update_grid_lines()

    def _on_xscroll(self, *args):
        self.tree.xview(*args)
        self._update_grid_lines()
    def _reload_current_file(self):
        if self.file_path:
            # EML-tiedostoille ei tehdä uudelleenlatausta otsikko-valintaa muutettaessa
            if not self.file_path.lower().endswith(".eml"):
                # Korjattu parametrin nimi: file_path -> path
                self.open_file(path=self.file_path)

    def add_empty_row(self):
        columns = self.tree["columns"]
        if not columns:
            return

        # Lisätään uusi rivi valitun rivin kohdalle; nykyinen rivi siirtyy alaspäin.
        # Jos riviä ei ole valittu, lisätään uusi rivi taulukon loppuun.
        empty_values = ["" for _ in columns]
        new_df_row = pd.DataFrame([empty_values], columns=list(columns))

        selected = self.tree.selection()
        insert_position = len(self.df)

        if selected:
            selected_id = str(selected[0])
            matching_positions = [
                position
                for position, index_value in enumerate(self.df.index)
                if str(index_value) == selected_id
            ]
            if matching_positions:
                insert_position = matching_positions[0]

        self.df = pd.concat(
            [
                self.df.iloc[:insert_position].copy(),
                new_df_row,
                self.df.iloc[insert_position:].copy(),
            ],
            ignore_index=True,
        ).fillna("")

        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        # Tyhjennetaan hakuehto, jotta juuri lisatty tyhja rivi naytetaan heti.
        self.search_var.set("")
        self.populate_tree(self.df)

        new_item = str(insert_position)

        # Vieritetään näkymä alas ja valitaan uusi rivi heti muokkausta varten
        self.tree.see(new_item)
        self.tree.selection_set(new_item)
        self._update_grid_lines()

        if hasattr(self, "status_var"):
            self.status_var.set(self.text["status_row_added"])

    def delete_row(self, row_id):
        """Poistaa taulukosta käyttäjän valitseman rivin."""
        matching_indices = [
            index_value
            for index_value in self.df.index
            if str(index_value) == str(row_id)
        ]
        if not matching_indices:
            return

        if not messagebox.askyesno(
            self.text["confirm_delete"],
            self.text["delete_selected_row"],
        ):
            return

        self.df = self.df.drop(index=matching_indices[0]).reset_index(drop=True)
        if (
            self.current_sheet == "EML viestit"
            and not getattr(self, "_eml_orientation_transposed", False)
        ):
            self._normalize_eml_record_names()
        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        self.filter_data()
        self.status_var.set(self.text["row_deleted"])

    def copy_row_to_table(self, row_id, target_sheet):
        if target_sheet == self.current_sheet or target_sheet not in self.sheets:
            return

        source_row_id = self._resolve_dataframe_row_id(row_id)
        if source_row_id not in self.df.index:
            return

        source_row = self.df.loc[source_row_id]
        target_df = self.sheets[target_sheet].copy()
        if self._is_empty_new_table(target_sheet, target_df):
            target_df = target_df.iloc[0:0].copy()

        target_widths = dict(
            self._sheet_column_widths.get(target_sheet, {})
        )
        for column_name in target_df.columns:
            column_key = str(column_name)
            if column_key not in target_widths:
                width, min_width, _anchor = self._measure_column_dimensions(
                    column_name,
                    data=target_df,
                    sheet_name=target_sheet,
                )
                target_widths[column_key] = (width, min_width)

        for column_name in source_row.index:
            if column_name not in target_df.columns:
                target_df[column_name] = ""
                width, min_width, _anchor = self._measure_column_dimensions(
                    column_name,
                    data=target_df,
                    sheet_name=target_sheet,
                )
                target_widths[str(column_name)] = (width, min_width)

        copied_row = {
            column_name: source_row.get(column_name, "")
            for column_name in target_df.columns
        }
        target_df = pd.concat(
            [
                target_df,
                pd.DataFrame([copied_row], columns=target_df.columns),
            ],
            ignore_index=True,
        ).fillna("")
        self.sheets[target_sheet] = target_df
        self._sheet_column_widths[target_sheet] = target_widths
        self._new_table_placeholders.pop(target_sheet, None)
        self.status_var.set(
            self.text["row_copied_to_table"].format(table=target_sheet)
        )

    def remove_duplicates(self):
        """Poistaa EML-tuplat tietuenimen perusteella ja muut tuplat täsmällisesti."""
        transposed_eml = (
            self.current_sheet == "EML viestit"
            and getattr(self, "_eml_orientation_transposed", False)
        )

        def eml_record_identity(value, position):
            name = "" if pd.isna(value) else str(value).strip()
            while True:
                cleaned_name = re.sub(r"^\d+\s*[-_]\s*", "", name, count=1)
                if cleaned_name == name:
                    break
                name = cleaned_name.strip()
            name = re.sub(r"\s+\(\d+\)$", "", name).strip()
            return name.casefold() if name else f"\0empty:{position}"

        if transposed_eml and "EML tietue" in self.df.index:
            record_names = pd.Series(
                [
                    eml_record_identity(self.df.at["EML tietue", column], position)
                    for position, column in enumerate(self.df.columns)
                ],
                index=self.df.columns,
                dtype=object,
            )
            duplicate_mask = record_names.duplicated(keep="first")
        elif (
            self.current_sheet == "EML viestit"
            and not transposed_eml
            and "EML tietue" in self.df.columns
        ):
            record_names = pd.Series(
                [
                    eml_record_identity(value, position)
                    for position, value in enumerate(self.df["EML tietue"])
                ],
                index=self.df.index,
                dtype=object,
            )
            duplicate_mask = record_names.duplicated(keep="first")
        else:
            comparison_df = (
                self.df.drop(index=["EML tietue", "Tiedosto"], errors="ignore").T
                if transposed_eml
                else (
                    self.df.drop(columns=["EML tietue", "Tiedosto"], errors="ignore")
                    if self.current_sheet == "EML viestit"
                    else self.df
                )
            )
            duplicate_mask = comparison_df.duplicated(keep="first")
        duplicate_count = int(duplicate_mask.sum())
        if duplicate_count == 0:
            self.status_var.set(self.text["no_duplicates"])
            return

        if not messagebox.askyesno(
            self.text["confirm_delete"],
            self.text["remove_duplicates_confirm"].format(count=duplicate_count),
        ):
            return

        if transposed_eml:
            self.df = self.df.loc[:, ~duplicate_mask.to_numpy()].copy()
            self._normalize_eml_record_names()
        else:
            self.df = self.df.loc[~duplicate_mask].reset_index(drop=True)
        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        self.filter_data()
        self.status_var.set(
            self.text["duplicates_removed"].format(count=duplicate_count)
        )


    def add_empty_column(self, at_column=None):
        # 1. Käytä simpledialog.askstring-funktiota (ei filedialog)
        col_name = simpledialog.askstring(
            self.text["new_column_title"],
            self.text["new_column_prompt"],
            parent=self.root,
        )
        if not col_name or not col_name.strip():
            return

        col_name = col_name.strip()
        current_cols = list(self.tree["columns"])

        # Estetään duplikaattinimet
        if col_name in current_cols:
            messagebox.showwarning(
                self.text["attention"],
                self.text["column_exists"].format(column=col_name),
            )
            return

        if at_column not in current_cols:
            at_column = self.selected_column if self.selected_column in current_cols else None
        insert_index = current_cols.index(at_column) if at_column else 0

        self.df.insert(insert_index, col_name, "")
        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        # 2. Talletetaan nykyisten sarakkeiden asetukset (myös tasaus ja minwidth)
        col_settings = {
            c: {
                "width": self.tree.column(c, "width"),
                "minwidth": self.tree.column(c, "minwidth"),
                "anchor": self.tree.column(c, "anchor"),
                "text": self.tree.heading(c, "text"),
            }
            for c in current_cols
        }

        # Lisää uusi sarake valitun sarakkeen kohdalle; vanha siirtyy oikealle.
        new_cols = current_cols.copy()
        new_cols.insert(insert_index, col_name)
        self.tree["columns"] = new_cols

        # Palautetaan vanhojen sarakkeiden asetukset
        for c in current_cols:
            self.tree.column(
                c,
                width=col_settings[c]["width"],
                minwidth=col_settings[c]["minwidth"],
                anchor=col_settings[c]["anchor"],
            )
            self.tree.heading(
                c,
                text=col_settings[c]["text"],
            )

        # Asetetaan uuden sarakkeen asetukset
        self.tree.heading(
            col_name,
            text=col_name,
        )
        self._fit_column_width(col_name)

        # 4. Päivitetään olemassa olevat rivit suoraan ilman poistamista (säilyttää tagit ja ID:t)
        for item_id in self.tree.get_children(""):
            row_vals = list(self.tree.item(item_id, "values"))
            row_vals.insert(insert_index, "")
            self.tree.item(item_id, values=row_vals)

        # Valitaan lisätty tyhjä sarake ja siirretään näkymä sen kohdalle.
        self.selected_column = col_name
        for column_name in new_cols:
            heading_text = f"▶ {column_name}" if column_name == col_name else str(column_name).replace("▶ ", "", 1)
            self.tree.heading(column_name, text=heading_text)
        self._highlight_selected_column()
        self._scroll_selected_column_into_view()
        if hasattr(self, "_update_grid_lines"):
            self._update_grid_lines()

        if hasattr(self, "status_var"):
            if at_column:
                self.status_var.set(
                    self.text["column_added_at"].format(
                        column=col_name,
                        at_column=at_column,
                    )
                )
            else:
                self.status_var.set(
                    self.text["column_added_start"].format(column=col_name)
                )



        
    def _update_grid_lines(self):
        for line in self.grid_lines:
            line.destroy()
        self.grid_lines.clear()

        columns = self.tree["columns"]
        if not columns:
            return

        grid_color = "#d3d3d3"
        tree_width = self.tree.winfo_width()
        tree_height = self.tree.winfo_height()

        # Haetaan ensimmäisen näkyvän rivin sijainti -> tästä saadaan otsikon tarkka alareuna!
        children = self.tree.get_children()
        header_height = self.row_height
        actual_row_height = self.row_height

        for item in children:
            bbox = self.tree.bbox(item)
            if bbox:  # bbox = (x, y, width, height)
                header_height = bbox[1]
                actual_row_height = bbox[3]
                break

        # 1. Pystysuorat ruudukkoviivat; dataruudukko alkaa rivinumeron jälkeen.
        row_number_width = self.tree.column("#0", "width")
        total_width = sum(self.tree.column(col, "width") for col in columns)
        first_frac, _ = self.tree.xview()
        scroll_offset = total_width * first_frac

        current_x = row_number_width - scroll_offset
        if 0 < row_number_width < tree_width:
            separator = tk.Frame(self.tree, bg="#9aa7b5", width=2, height=tree_height - header_height)
            separator.place(x=row_number_width - 1, y=header_height)
            self.grid_lines.append(separator)

        for col in columns:
            col_width = self.tree.column(col, "width")
            current_x += col_width

            if 0 < current_x < tree_width:
                v_line = tk.Frame(self.tree, bg=grid_color, width=1, height=tree_height - header_height)
                v_line.place(x=int(current_x), y=header_height)
                self.grid_lines.append(v_line)

        # 2. Vaakasuorat ruudukkoviivat
        content_left = max(0, row_number_width)
        line_width = min(int(total_width - scroll_offset), tree_width - content_left)
        if line_width > 0:
            current_y = header_height + actual_row_height
            while current_y < tree_height:
                h_line = tk.Frame(self.tree, bg=grid_color, width=line_width, height=1)
                h_line.place(x=content_left, y=current_y)
                self.grid_lines.append(h_line)
                current_y += actual_row_height

        selected_column = getattr(self, "selected_column", None)
        if selected_column in columns:
            selected_index = columns.index(selected_column)
            selected_x = row_number_width - scroll_offset + sum(
                self.tree.column(col, "width") for col in columns[:selected_index]
            )
            selected_width = self.tree.column(selected_column, "width")
            highlight_color = "#2878d0"

            for edge_x in (selected_x, selected_x + selected_width - 2):
                if 0 <= edge_x < tree_width:
                    edge = tk.Frame(
                        self.tree,
                        bg=highlight_color,
                        width=2,
                        height=max(0, tree_height - header_height),
                    )
                    edge.place(x=int(edge_x), y=header_height)
                    self.grid_lines.append(edge)

            visible_left = max(0, int(selected_x))
            visible_right = min(tree_width, int(selected_x + selected_width))
            if visible_right > visible_left:
                top_edge = tk.Frame(
                    self.tree,
                    bg=highlight_color,
                    height=2,
                    width=visible_right - visible_left,
                )
                top_edge.place(x=visible_left, y=max(0, header_height - 2))
                self.grid_lines.append(top_edge)

    
    @staticmethod
    def _clean_eml_text(value, preserve_lines=False):
        text = html.unescape(str(value or ""))
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        cleaned = []
        for character in text:
            category = unicodedata.category(character)
            if character in ("\n", "\t"):
                if preserve_lines or character == "\t":
                    cleaned.append(character)
                continue
            if category.startswith("C"):
                continue
            cleaned.append(character)

        result = "".join(cleaned)
        result = "\n".join(line.rstrip() for line in result.split("\n"))
        if preserve_lines:
            result = re.sub(r"\n{3,}", "\n\n", result).strip()
        else:
            result = re.sub(r"[ \t]{2,}", " ", result)
            result = " ".join(result.split())
        return result

    @staticmethod
    def _safe_eml_filename(value, fallback="eml_viesti"):
        name = unicodedata.normalize("NFKC", str(value or "")).strip()
        name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
        name = re.sub(r"\s+", " ", name).strip(" .")
        return name or fallback

    @staticmethod
    def _clean_eml_header_name(value):
        name = unicodedata.normalize("NFKC", str(value or "")).strip()
        name = "".join(
            character
            for character in name
            if unicodedata.category(character)[0] != "C"
        )
        name = re.sub(r"[\s:]+", "-", name).strip("- ")
        return name

    @staticmethod
    def _clean_eml_header_value(value):
        text = html.unescape(str(value or "")).replace("\r", " ").replace("\n", " ")
        text = "".join(
            character
            for character in text
            if unicodedata.category(character)[0] != "C"
        )
        return re.sub(r"\s+", " ", text).strip()

    def open_eml_files(self):
        paths = filedialog.askopenfilenames(
            title=self.text["eml_open_title"],
            filetypes=[
                (self.text["eml_files_filter"], "*.eml"),
                (self.text["all_files_filter"], "*.*"),
            ],
        )
        if paths:
            self._eml_orientation_transposed = False
            self.open_file(list(paths), append=False)

    def _enable_file_drop(self):
        if os.name != "nt":
            return

        from ctypes import wintypes

        subclass_proc_type = ctypes.WINFUNCTYPE(
            ctypes.c_ssize_t,
            wintypes.HWND,
            wintypes.UINT,
            wintypes.WPARAM,
            wintypes.LPARAM,
            ctypes.c_size_t,
            ctypes.c_size_t,
        )

        self._set_window_subclass = ctypes.windll.comctl32.SetWindowSubclass
        self._set_window_subclass.argtypes = [
            wintypes.HWND,
            subclass_proc_type,
            ctypes.c_size_t,
            ctypes.c_size_t,
        ]
        self._set_window_subclass.restype = wintypes.BOOL

        self._remove_window_subclass = ctypes.windll.comctl32.RemoveWindowSubclass
        self._remove_window_subclass.argtypes = [
            wintypes.HWND,
            subclass_proc_type,
            ctypes.c_size_t,
        ]
        self._remove_window_subclass.restype = wintypes.BOOL

        self._def_subclass_proc = ctypes.windll.comctl32.DefSubclassProc
        self._def_subclass_proc.argtypes = [
            wintypes.HWND,
            wintypes.UINT,
            wintypes.WPARAM,
            wintypes.LPARAM,
        ]
        self._def_subclass_proc.restype = ctypes.c_ssize_t

        self._drag_accept_files = ctypes.windll.shell32.DragAcceptFiles
        self._drag_accept_files.argtypes = [wintypes.HWND, wintypes.BOOL]
        self._drag_accept_files.restype = None

        self._drag_query_file = ctypes.windll.shell32.DragQueryFileW
        self._drag_query_file.argtypes = [
            wintypes.HANDLE,
            wintypes.UINT,
            wintypes.LPWSTR,
            wintypes.UINT,
        ]
        self._drag_query_file.restype = wintypes.UINT

        self._drag_finish = ctypes.windll.shell32.DragFinish
        self._drag_finish.argtypes = [wintypes.HANDLE]
        self._drag_finish.restype = None

        subclass_id = id(self)

        def window_proc(hwnd, message, wparam, lparam, _subclass_id, _ref_data):
            if message == 0x0233:  # WM_DROPFILES
                error = None
                try:
                    paths = self._paths_from_drop(wparam)
                    self.root.after_idle(self._process_dropped_files, paths)
                except Exception as exception:
                    error = exception
                finally:
                    try:
                        self._drag_finish(wparam)
                    except Exception as exception:
                        if error is None:
                            error = exception
                if error is not None:
                    try:
                        self.root.after_idle(self._show_drop_error, error)
                    except tk.TclError:
                        pass
                return 0
            return self._def_subclass_proc(hwnd, message, wparam, lparam)

        self._drop_callback = subclass_proc_type(window_proc)
        try:
            for widget in self._all_widgets(self.root):
                hwnd = widget.winfo_id()
                if hwnd in self._drop_windows:
                    continue
                if not self._set_window_subclass(
                    hwnd,
                    self._drop_callback,
                    subclass_id,
                    0,
                ):
                    raise ctypes.WinError()
                self._drop_windows.append(hwnd)
                self._drag_accept_files(hwnd, True)
        except OSError as error:
            self._disable_file_drop()
            messagebox.showerror(
                self.text["drop_unavailable_title"],
                str(error),
                parent=self.root,
            )

    @staticmethod
    def _all_widgets(widget):
        yield widget
        for child in widget.winfo_children():
            yield from ODSViewerApp._all_widgets(child)

    def _paths_from_drop(self, drop_handle):
        count = self._drag_query_file(drop_handle, 0xFFFFFFFF, None, 0)
        paths = []
        for index in range(count):
            length = self._drag_query_file(drop_handle, index, None, 0)
            buffer = ctypes.create_unicode_buffer(length + 1)
            self._drag_query_file(drop_handle, index, buffer, length + 1)
            paths.append(buffer.value)
        return paths

    def _open_dropped_files(self, paths):
        paths = [str(path) for path in paths if Path(path).is_file()]
        if not paths:
            return

        supported_suffixes = {
            ".ods", ".xlsx", ".xml", ".json", ".txt", ".csv",
            ".py", ".vcf", ".ba2", ".eml"
        }
        unsupported_paths = [
            path for path in paths
            if Path(path).suffix.casefold() not in supported_suffixes
        ]
        if unsupported_paths:
            names = ", ".join(Path(path).name for path in unsupported_paths)
            messagebox.showwarning(
                self.text["unsupported_files_title"],
                f"{self.text['unsupported_files_message']}\n{names}",
                parent=self.root,
            )
            paths = [
                path for path in paths
                if Path(path).suffix.casefold() in supported_suffixes
            ]
        if not paths:
            return

        eml_paths = [
            path
            for path in paths
            if Path(path).suffix.casefold() == ".eml"
        ]
        other_paths = [
            path
            for path in paths
            if Path(path).suffix.casefold() != ".eml"
        ]

        if eml_paths:
            append_eml = (
                getattr(self, "current_sheet", None) == "EML viestit"
                and bool(getattr(self, "df", None) is not None and not self.df.empty)
            )
            if not append_eml:
                self._eml_orientation_transposed = False
            self.open_file(eml_paths, append=append_eml)

        for path in other_paths:
            self.open_file(path, append=True)

        if hasattr(self, "status_var"):
            self.status_var.set(f"Raahattu {len(paths)} tiedostoa.")

    def _process_dropped_files(self, paths):
        try:
            self._open_dropped_files(paths)
        except Exception as error:
            self._show_drop_error(error)

    def _show_drop_error(self, error):
        messagebox.showerror(
            self.text["drop_open_error_title"],
            str(error),
            parent=self.root,
        )

    def _disable_file_drop(self):
        if not hasattr(self, "_remove_window_subclass"):
            return
        for hwnd in self._drop_windows:
            if hasattr(self, "_drag_accept_files"):
                self._drag_accept_files(hwnd, False)
            self._remove_window_subclass(
                hwnd,
                self._drop_callback,
                id(self),
            )
        self._drop_windows.clear()

    def _close(self):
        self._disable_file_drop()
        self.root.destroy()

    def open_all_eml_files(self):
        folder = filedialog.askdirectory(
            title=self.text["eml_open_all_title"],
            mustexist=True,
        )
        if not folder:
            return

        paths = sorted(
            str(path)
            for path in Path(folder).rglob("*")
            if path.is_file() and path.suffix.casefold() == ".eml"
        )
        if not paths:
            messagebox.showinfo(
                self.text["no_eml_files_title"],
                f"{self.text['no_eml_files_message']}\n{folder}",
                parent=self.root,
            )
            return

        if "EML viestit" in self.sheets:
            if self.current_sheet and self.current_sheet in self.sheets:
                self._capture_sheet_column_widths()
                self.sheets[self.current_sheet] = self.df
                if self.current_sheet == "EML viestit":
                    self._sync_eml_body_registry()
            self.current_sheet = "EML viestit"
            self.df = self.sheets[self.current_sheet]
            self._eml_orientation_transposed = (
                "EML viestit" in getattr(self, "_transposed_sheets", set())
            )
            self.sheet_var.set(self.current_sheet)
            self.search_var.set("")
            self.populate_tree(self.df)
            self.open_file(paths, append=True)
            self._normalize_eml_record_names()
            self.populate_tree(self.df)
        elif not self.sheets:
            self._eml_orientation_transposed = False
            self.open_file(paths, append=False)
        else:
            try:
                if self.current_sheet and self.current_sheet in self.sheets:
                    self._capture_sheet_column_widths()
                    self.sheets[self.current_sheet] = self.df
                new_sheets = self._open_eml_sheets(paths)
                sheet_name = self._unique_sheet_name("EML viestit")
                self.sheets[sheet_name] = new_sheets["EML viestit"]
                self.current_sheet = sheet_name
                self.df = self.sheets[sheet_name]
                self._eml_orientation_transposed = False
                self._transposed_sheets.discard(sheet_name)
                self.sheet_combo["values"] = list(self.sheets)
                self.sheet_combo.configure(state="readonly")
                self.sheet_var.set(sheet_name)
                self.file_path = paths[0]
                self.search_var.set("")
                self.populate_tree(self.df)
            except Exception as error:
                messagebox.showerror(
                    self.text["error"],
                    f"{self.text['eml_open_failed_title']}:\n{error}",
                    parent=self.root,
                )

    def _eml_part_text(self, part):
        payload = part.get_payload(decode=True)
        if payload is None:
            content = part.get_content()
            return content if isinstance(content, str) else ""

        charset = part.get_content_charset() or "utf-8"
        try:
            return payload.decode(charset, errors="replace")
        except LookupError:
            return payload.decode("utf-8", errors="replace")

    def _eml_body_text(self, message):
        plain_parts = []
        html_parts = []
        for part in message.walk():
            if part.is_multipart():
                continue
            if part.get_content_disposition() == "attachment" or part.get_filename():
                continue
            content_type = part.get_content_type()
            if content_type == "text/plain":
                plain_parts.append(self._eml_part_text(part))
            elif content_type == "text/html":
                html_parts.append(self._eml_part_text(part))

        if plain_parts:
            return "\n\n".join(text for text in plain_parts if text.strip())
        if html_parts:
            extractor = _EMLHTMLTextExtractor()
            extractor.feed("\n".join(html_parts))
            return "".join(extractor.parts).strip()
        return ""

    def _ask_attachment_folder_name(self):
        folder_name = simpledialog.askstring(
            self.text["attachment_folder_name_title"],
            self.text["attachment_folder_name_prompt"],
            initialvalue=self.text["attachment_folder_name_default"],
            parent=self.root,
        )
        if folder_name is None:
            return None

        folder_name = folder_name.strip()
        invalid_folder_name = (
            not folder_name
            or folder_name in {".", ".."}
            or folder_name != Path(folder_name).name
            or folder_name[-1:] in {".", " "}
            or any(
                character in '<>:"/\\|?*' or ord(character) < 32
                for character in folder_name
            )
        )
        if invalid_folder_name:
            messagebox.showwarning(
                self.text["attachment_folder_name_title"],
                self.text["attachment_folder_name_invalid"],
                parent=self.root,
            )
            return self.text["attachment_folder_name_default"]
        return folder_name

    @staticmethod
    def _create_unique_attachment_dir(parent, folder_name):
        suffix = 1
        while True:
            unique_name = (
                folder_name if suffix == 1 else f"{folder_name}_{suffix}"
            )
            attachment_dir = Path(parent) / unique_name
            try:
                attachment_dir.mkdir()
            except FileExistsError:
                suffix += 1
                continue
            return attachment_dir

    def _save_eml_attachments(self, message, eml_path, attachment_dir):
        """Tallentaa EML-viestin liitteet yhteiseen eräkohtaiseen kansioon."""
        eml_file_path = Path(eml_path)
        eml_stem = self._safe_eml_filename(eml_file_path.stem)
        sub_dir = Path(attachment_dir)

        saved_paths = []
        attachment_index = 1
        message_number = None

        for part in message.walk():
            if part.is_multipart():
                continue

            filename = part.get_filename()
            if not filename and part.get_content_disposition() != "attachment":
                continue

            sub_dir.mkdir(parents=True, exist_ok=True)
            if message_number is None:
                used_numbers = []
                for existing_path in sub_dir.iterdir():
                    if not existing_path.is_file():
                        continue
                    match = re.match(r"^(\d+)_", existing_path.name)
                    if match:
                        used_numbers.append(int(match.group(1)))
                message_number = max(used_numbers, default=0) + 1

            clean_name = self._safe_eml_filename(
                self._clean_eml_text(filename or f"liite_{attachment_index}.bin")
            )
            prefixed_name = f"{message_number:02d}_{eml_stem}_{clean_name}"
            destination = sub_dir / prefixed_name

            counter = 2
            while destination.exists():
                destination = sub_dir / (
                    f"{message_number:02d}_{eml_stem}_{counter}_{clean_name}"
                )
                counter += 1

            payload = part.get_payload(decode=True)
            if payload is not None:
                with open(destination, "wb") as attachment_file:
                    attachment_file.write(payload)
                saved_paths.append(str(destination))
                attachment_index += 1

        return saved_paths

    def _open_eml_attachment(self, value):
        existing_paths = self._get_existing_eml_attachment_paths(value)
        if not existing_paths:
            messagebox.showinfo(
                self.text["attachment_missing_title"],
                self.text["attachment_missing_message"],
                parent=self.root,
            )
            return

        self._show_one_eml_attachment_in_explorer(str(existing_paths[0]))

    def _open_one_eml_attachment(self, path_value):
        attachment_path = Path(str(path_value or "").strip())
        if not attachment_path.exists():
            messagebox.showinfo(
                self.text["attachment_missing_title"],
                f"{self.text['attachment_not_found_message']}\n{attachment_path}",
                parent=self.root,
            )
            return

        try:
            os.startfile(str(attachment_path.resolve()))
            self.status_var.set(f"Avataan liite: {attachment_path.name}")
        except (OSError, AttributeError) as error:
            messagebox.showerror(
                self.text["attachment_open_failed_title"],
                str(error),
                parent=self.root,
            )

    def _get_existing_eml_attachment_paths(self, value):
        paths = []
        for raw_path in str(value or "").split(";"):
            path = raw_path.strip()
            if not path:
                continue
            attachment_path = Path(path)
            if attachment_path.exists():
                paths.append(attachment_path)
        return paths

    @staticmethod
    def _calc_hyperlink_formula(paths, label=None):
        if not paths:
            return ""

        formulas = []
        for path in paths:
            url = path.resolve().as_uri().replace('"', '""')
            link_label = (
                str(label)
                if label is not None
                else path.name
            ).replace('"', '""')
            formulas.append(f'HYPERLINK("{url}";"{link_label}")')
        return "=" + "&CHAR(10)&".join(formulas)

    @staticmethod
    def _ods_hyperlink_path(href, ods_file_path):
        from urllib.parse import unquote, urlparse

        href_text = str(href or "").strip()
        if not href_text:
            return None

        direct_path = Path(href_text)
        if direct_path.is_absolute():
            return direct_path

        parsed_href = urlparse(href_text)
        if parsed_href.scheme.casefold() == "file":
            path = unquote(parsed_href.path)
            if os.name == "nt":
                if parsed_href.netloc and parsed_href.netloc.casefold() != "localhost":
                    path = "\\\\" + parsed_href.netloc + path.replace("/", "\\")
                elif re.match(r"^/[A-Za-z]:/", path):
                    path = path[1:].replace("/", "\\")
                else:
                    path = path.replace("/", "\\")
            elif parsed_href.netloc and parsed_href.netloc.casefold() != "localhost":
                path = f"//{parsed_href.netloc}{path}"
            return Path(path)

        if not parsed_href.scheme:
            return (Path(ods_file_path).parent / unquote(href_text)).resolve()
        return None

    def _restore_ods_attachment_links(
        self,
        ods_file_path,
        sheet_frames,
        has_header=True,
    ):
        from odf.namespaces import TABLENS, XLINKNS
        from odf.opendocument import load
        from odf.table import Table, TableCell, TableRow
        from odf.teletype import extractText
        from odf.text import A

        document = load(str(ods_file_path))
        for table in document.spreadsheet.getElementsByType(Table):
            sheet_name = table.getAttribute("name")
            sheet_df = sheet_frames.get(sheet_name)
            if sheet_df is None:
                continue

            rows = table.getElementsByType(TableRow)
            if not rows:
                continue
            headers = [
                extractText(cell).strip()
                for cell in rows[0].getElementsByType(TableCell)
            ]
            if has_header:
                link_column_indexes = [
                    column_index
                    for column_index, column_name in enumerate(headers)
                    if column_name in ("Tiedosto", "Liitteet")
                    and column_index < len(sheet_df.columns)
                ]
            else:
                link_column_indexes = list(range(len(sheet_df.columns)))
            if not link_column_indexes:
                continue

            data_rows = rows[1:] if has_header else rows
            for data_row_index, row in enumerate(data_rows):
                if data_row_index >= len(sheet_df.index):
                    break
                cells = row.getElementsByType(TableCell)
                for column_index in link_column_indexes:
                    if column_index >= len(cells):
                        continue

                    cell = cells[column_index]
                    hrefs = [
                        link.attributes.get((XLINKNS, "href"), "")
                        for link in cell.getElementsByType(A)
                    ]
                    if not hrefs:
                        formula = cell.attributes.get((TABLENS, "formula"), "")
                        hrefs = [
                            value.replace('""', '"')
                            for value in re.findall(
                                r'HYPERLINK\("((?:[^"]|"")*)"',
                                formula,
                                flags=re.IGNORECASE,
                            )
                        ]

                    paths = [
                        self._ods_hyperlink_path(href, ods_file_path)
                        for href in hrefs
                    ]
                    paths = [path for path in paths if path is not None]
                    if paths:
                        sheet_df.at[
                            sheet_df.index[data_row_index],
                            sheet_df.columns[column_index],
                        ] = "; ".join(str(path) for path in paths)

    def _show_eml_attachment_in_explorer(self, value):
        existing_paths = self._get_existing_eml_attachment_paths(value)
        if not existing_paths:
            messagebox.showinfo(
                self.text["attachment_missing_title"],
                self.text["attachment_missing_message"],
                parent=self.root,
            )
            return

        if len(existing_paths) == 1:
            subprocess.run(
                ["explorer.exe", "/select,", str(existing_paths[0].resolve())],
                check=False,
            )
            self.status_var.set(
                f"Näytetään liite Resurssienhallinnassa: {existing_paths[0].name}"
            )
        else:
            subprocess.run(
                ["explorer.exe", str(existing_paths[0].parent.resolve())],
                check=False,
            )
            self.status_var.set(
                f"Avataan liitekansio Resurssienhallinnassa: {existing_paths[0].parent}"
            )

    def _show_one_eml_attachment_in_explorer(self, path_value):
        attachment_path = Path(str(path_value or "").strip())
        if not attachment_path.exists():
            messagebox.showinfo(
                self.text["attachment_missing_title"],
                f"{self.text['attachment_not_found_message']}\n{attachment_path}",
                parent=self.root,
            )
            return

        subprocess.run(
            ["explorer.exe", "/select,", str(attachment_path.resolve())],
            check=False,
        )
        self.status_var.set(
            f"Näytetään liite Resurssienhallinnassa: {attachment_path.name}"
        )

    def _open_eml_sheets(self, paths):
        records = []
        header_names = []
        header_columns = {}
        errors = []
        seen_paths = set()
        save_attachments = None
        attachment_folder_name = None
        remove_eml_record_number = None
        attachment_dirs = {}

        total_paths = len(paths)

        def update_read_progress(processed):
            if processed == total_paths or processed % 50 == 0:
                self.status_var.set(
                    self.text["eml_batch_reading"].format(
                        processed=processed,
                        total=total_paths,
                    )
                )
                self.root.update_idletasks()

        self.status_var.set(
            self.text["eml_batch_reading"].format(
                processed=0,
                total=total_paths,
            )
        )
        self.root.update_idletasks()

        for path_index, eml_path in enumerate(paths, start=1):
            normalized_path = os.path.normcase(os.path.abspath(str(eml_path)))
            if normalized_path in seen_paths:
                update_read_progress(path_index)
                continue
            seen_paths.add(normalized_path)

            try:
                with open(eml_path, "rb") as eml_file:
                    message = BytesParser(policy=policy.default).parse(eml_file)

                source_name = Path(eml_path).stem
                if remove_eml_record_number is None:
                    if re.match(r"^\d+_", source_name):
                        remove_eml_record_number = messagebox.askyesno(
                            self.text["eml_record_number_title"],
                            self.text["eml_record_number_prompt"],
                            parent=self.root,
                        )
                    else:
                        remove_eml_record_number = False

                has_attachments = any(
                    not part.is_multipart()
                    and (
                        part.get_filename()
                        or part.get_content_disposition() == "attachment"
                    )
                    for part in message.walk()
                )
                if has_attachments:
                    if save_attachments is None:
                        attachment_folder_name = (
                            self._ask_attachment_folder_name()
                        )
                        save_attachments = attachment_folder_name is not None
                    if save_attachments:
                        source_dir = Path(eml_path).parent
                        source_dir_key = os.path.normcase(
                            os.path.abspath(str(source_dir))
                        )
                        if source_dir_key not in attachment_dirs:
                            attachment_dirs[source_dir_key] = (
                                self._create_unique_attachment_dir(
                                    source_dir,
                                    attachment_folder_name,
                                )
                            )
                        attachment_dir = attachment_dirs[source_dir_key]
                        attachment_paths = self._save_eml_attachments(
                            message,
                            eml_path,
                            attachment_dir,
                        )
                    else:
                        attachment_paths = []
                else:
                    attachment_paths = []
                record = {
                    "Tiedosto": self._clean_eml_text(str(eml_path)),
                    "Sisältö": self._clean_eml_text(
                        self._eml_body_text(message),
                        preserve_lines=True,
                    ),
                    "Liitteet": "; ".join(attachment_paths),
                }
                for header_name, header_value in message.items():
                    column_name = self._clean_eml_text(str(header_name))
                    normalized_name = column_name.casefold()
                    if normalized_name not in header_columns:
                        header_columns[normalized_name] = column_name
                        header_names.append(column_name)

                    canonical_column = header_columns[normalized_name]
                    value = self._clean_eml_text(str(header_value))
                    if canonical_column in record:
                        existing_value = str(record[canonical_column])
                        if value and value not in existing_value.split("; "):
                            record[canonical_column] = (
                                f"{existing_value}; {value}"
                                if existing_value
                                else value
                            )
                    else:
                        record[canonical_column] = value
                records.append(record)
            except Exception as error:
                errors.append(f"{eml_path}: {error}")
            finally:
                update_read_progress(path_index)

        if not records:
            raise ValueError("EML-tiedostoista ei voitu lukea viestejä.\n" + "\n".join(errors))
        if errors:
            messagebox.showwarning(
                self.text["some_eml_failed_title"],
                "\n".join(errors),
                parent=self.root,
            )

        field_names = ["EML tietue", "Tiedosto", "Sisältö", "Liitteet"] + header_names
        records_for_df = []
        used_names = set()
        for record_number, record in enumerate(records, start=1):
            source_path = record.get("Tiedosto", "")
            source_name = Path(source_path).stem if source_path else f"EML_{record_number}"
            base_name = (
                re.sub(r"^\d+_", "", source_name, count=1) or source_name
                if remove_eml_record_number
                else source_name
            )
            record_name = base_name
            duplicate_number = 2
            while record_name in used_names:
                record_name = f"{base_name} ({duplicate_number})"
                duplicate_number += 1
            used_names.add(record_name)
            record_row = {"EML tietue": record_name}
            record_row.update(record)
            records_for_df.append(record_row)

        df = pd.DataFrame(records_for_df, columns=field_names).fillna("")
        df = df.astype(object)
        self._eml_bodies_by_record = {
            str(record_row["EML tietue"]): str(record_row.get("Sisältö", "") or "")
            for record_row in records_for_df
        }
        return {"EML viestit": df}

    @staticmethod
    def _replace_eml_body(message, text):
        cleaned_body = "".join(
            character
            for character in str(text or "")
            if unicodedata.category(character)[0] != "C"
            or character in "\r\n\t"
        ).replace("\r\n", "\n").replace("\r", "\n")

        if not message.is_multipart():
            if message.get_content_maintype() == "multipart":
                del message["Content-Type"]
            message.set_content(cleaned_body)
            return

        body_parts = []

        def find_body_parts(parent):
            payload = parent.get_payload()
            if not isinstance(payload, list):
                return
            for part in list(payload):
                if part.is_multipart():
                    find_body_parts(part)
                elif (
                    part.get_content_disposition() != "attachment"
                    and not part.get_filename()
                    and part.get_content_type() in ("text/plain", "text/html")
                ):
                    body_parts.append((parent, part))

        find_body_parts(message)
        if not body_parts:
            new_part = EmailMessage(policy=policy.default)
            new_part.set_content(cleaned_body)
            message.get_payload().insert(0, new_part)
            return

        first_parent, first_part = body_parts[0]
        if first_part.get_content_maintype() == "multipart":
            new_part = EmailMessage(policy=policy.default)
            new_part.set_content(cleaned_body)
            parent_parts = first_parent.get_payload()
            parent_parts[parent_parts.index(first_part)] = new_part
        else:
            first_part.set_content(cleaned_body)
        for parent, part in body_parts[1:]:
            parent.get_payload().remove(part)

    def _row_to_eml_message(self, row):
        source_path = str(row.get("Tiedosto", "") or "")
        message = None
        if source_path and os.path.isfile(source_path):
            try:
                with open(source_path, "rb") as eml_file:
                    message = BytesParser(policy=policy.default).parse(eml_file)
            except (OSError, ValueError):
                message = None

        if message is None:
            message = EmailMessage(policy=policy.default)

        core_columns = {"Tiedosto", "Sisältö", "Liitteet"}
        if isinstance(row, pd.Series):
            row_headers = list(row.index)
        else:
            row_headers = list(row.keys())

        for eml_name in row_headers:
            if eml_name in core_columns or str(eml_name) == "EML tietue":
                continue
            header_name = self._clean_eml_header_name(eml_name)
            if not header_name:
                continue
            value = self._clean_eml_header_value(row.get(eml_name, "") or "")
            if not value:
                # Poista tyhjät header-arvot
                if header_name in message:
                    del message[header_name]
                continue
            if header_name in message:
                message.replace_header(header_name, value)
            else:
                message[header_name] = value

        self._replace_eml_body(message, str(row.get("Sisältö", "") or ""))
        return message

    def _get_selected_eml_row(self):
        if self.current_sheet != "EML viestit":
            messagebox.showinfo(
                self.text["select_eml_table"],
                self.text["select_eml_first_message"],
                parent=self.root,
            )
            return None

        if "Sisältö" in self.df.index:
            record_name = getattr(self, "selected_column", None)
            if record_name not in self.df.columns:
                messagebox.showinfo(
                    self.text["select_eml_record_title"],
                    self.text["select_eml_column_message"],
                    parent=self.root,
                )
                return None
            return self.df[record_name]

        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo(
                self.text["select_eml_record_title"],
                self.text["select_eml_row_message"],
                parent=self.root,
            )
            return None
        row_id = str(selection[0])
        matching_indices = [
            index
            for index in self.df.index
            if str(index) == row_id
        ]
        if not matching_indices:
            return None
        return self.df.loc[matching_indices[0]]

    def save_selected_as_eml(self):
        row = self._get_selected_eml_row()
        if row is None:
            return

        record_name = str(row.get("EML tietue", "") or "")
        source_path = str(row.get("Tiedosto", "") or "")
        initial_dir = str(Path(source_path).parent) if source_path else None
        if record_name:
            stem = self._safe_eml_filename(record_name)
        elif source_path:
            stem = self._safe_eml_filename(Path(source_path).stem)
        else:
            stem = "eml_viesti"

        save_path = filedialog.asksaveasfilename(
            title=self.text["eml_save_title"],
            initialdir=initial_dir,
            initialfile=f"{stem}.eml",
            defaultextension=".eml",
            filetypes=[
                (self.text["eml_file_filter"], "*.eml"),
                (self.text["all_files_filter"], "*.*"),
            ],
        )
        if not save_path:
            return

        try:
            message = self._row_to_eml_message(row)
            eml_bytes = message.as_bytes(policy=policy.default)
            with open(save_path, "wb") as eml_file:
                eml_file.write(eml_bytes)
        except FileExistsError:
            messagebox.showerror(
                self.text["file_exists_title"],
                self.text["file_exists_message"],
                parent=self.root,
            )
        except (OSError, ValueError, TypeError, UnicodeError, MessageError, AttributeError) as error:
            messagebox.showerror(
                self.text["eml_save_failed_title"],
                str(error),
                parent=self.root,
            )

    def _normalize_eml_record_names(self, dataframe=None):
        active_sheet = dataframe is None
        dataframe = self.df if active_sheet else dataframe
        if active_sheet and self.current_sheet != "EML viestit" and (
            "EML tietue" not in dataframe.columns
            and "EML tietue" not in dataframe.index
        ):
            return {}

        def unique_name(current_name, source_path, used_names):
            name = "" if pd.isna(current_name) else str(current_name).strip()
            while True:
                cleaned_name = re.sub(
                    r"^\d+\s*[-_]\s*",
                    "",
                    name,
                    count=1,
                )
                if cleaned_name == name:
                    break
                name = cleaned_name.strip()
            if not name or name.isdigit():
                name = (
                    Path(str(source_path)).stem
                    if not pd.isna(source_path) and source_path
                    else "Uusi EML"
                )
            base_name = name
            suffix = 2
            while name.casefold() in used_names:
                name = f"{base_name} ({suffix})"
                suffix += 1
            used_names.add(name.casefold())
            return name

        column_mapping = {}
        if "EML tietue" in dataframe.index and "Sisältö" in dataframe.index:
            record_columns = [
                column
                for column in dataframe.columns
                if str(column) != "EML tietue"
            ]
            used_names = set()
            for old_column in record_columns:
                record_name = dataframe.at["EML tietue", old_column]
                source_path = (
                    dataframe.at["Tiedosto", old_column]
                    if "Tiedosto" in dataframe.index
                    else ""
                )
                new_name = unique_name(
                    record_name or old_column,
                    source_path,
                    used_names,
                )
                column_mapping[old_column] = new_name

            dataframe.rename(columns=column_mapping, inplace=True)
            for new_name in column_mapping.values():
                dataframe.at["EML tietue", new_name] = new_name
        elif "EML tietue" in dataframe.columns:
            used_names = set()
            for row_index, row in dataframe.iterrows():
                dataframe.at[row_index, "EML tietue"] = unique_name(
                    row.get("EML tietue", ""),
                    row.get("Tiedosto", ""),
                    used_names,
                )

        if active_sheet and self.current_sheet == "EML viestit":
            self._eml_bodies_by_record.clear()
            self._sync_eml_body_registry()
            if self.current_sheet in self.sheets:
                self.sheets[self.current_sheet] = dataframe
        elif active_sheet and self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = dataframe
        return column_mapping

    def save_all_as_eml(self):
        if self.current_sheet != "EML viestit" or self.df is None or self.df.empty:
            messagebox.showinfo(
                self.text["no_eml_rows_title"],
                self.text["no_eml_rows_message"],
                parent=self.root,
            )
            return

        output_dir = filedialog.askdirectory(
            title=self.text["save_eml_dir_title"],
            mustexist=True,
        )
        if not output_dir:
            return

        # Kysytään halutaanko numerointi tiedostojen nimiin
        add_numbering = messagebox.askyesno(
            self.text["eml_save_title"],
            "Lisätä numerointi tiedostojen nimiin (01_, 02_, ...)?",
            parent=self.root,
        )

        record_names = list(self.df["EML tietue"].astype(str)) if "EML tietue" in self.df.columns else [
            f"{index + 1:02d}" for index in range(len(self.df))
        ]
        if "Sisältö" in self.df.index:
            record_names = list(self.df.columns)

        digits = max(2, len(str(len(record_names))))
        destinations = []
        for index, record_name in enumerate(record_names, start=1):
            if "Sisältö" in self.df.index:
                row = self.df[record_name]
            else:
                row = self.df.iloc[index - 1]
            filename = self._safe_eml_filename(
                record_name,
                fallback=f"eml_viesti_{index}",
            )
            if add_numbering:
                destinations.append(
                    Path(output_dir) / f"{index:0{digits}d}_{filename}.eml"
                )
            else:
                destinations.append(
                    Path(output_dir) / f"{filename}.eml"
                )

        saved_count = 0
        skipped_count = 0
        failures = []
        for record_index, (record_name, destination) in enumerate(
            zip(record_names, destinations)
        ):
            if destination.exists():
                skipped_count += 1
            else:
                output_created = False
                try:
                    if "Sisältö" in self.df.index:
                        row = self.df[record_name]
                    else:
                        row = self.df.iloc[record_index]
                    message = self._row_to_eml_message(row)
                    eml_bytes = message.as_bytes(policy=policy.default)
                    with open(destination, "wb") as eml_file:
                        output_created = True
                        eml_file.write(eml_bytes)
                    saved_count += 1
                except (
                    OSError,
                    ValueError,
                    TypeError,
                    UnicodeError,
                    MessageError,
                    LookupError,
                    AttributeError,
                    OverflowError,
                    RuntimeError,
                ) as error:
                    error_text = str(error)
                    if output_created:
                        try:
                            destination.unlink()
                        except OSError as cleanup_error:
                            error_text += (
                                f"\nPartial output could not be removed: "
                                f"{cleanup_error}"
                            )
                    failures.append(
                        f"{record_index + 1}: {destination.name}: {error_text}"
                    )

            if (record_index + 1) % 50 == 0:
                self.status_var.set(
                    self.text["eml_batch_saving"].format(
                        processed=record_index + 1,
                        total=len(destinations),
                    )
                )
                self.root.update_idletasks()

        if failures or skipped_count:
            error_details = failures[:10]
            if len(failures) > len(error_details):
                error_details.append(
                    f"... {len(failures) - len(error_details)} more errors."
                )
            result_message = self.text["eml_batch_result"].format(
                saved=saved_count,
                total=len(destinations),
                skipped=skipped_count,
                failed=len(failures),
                errors="\n".join(error_details),
            )
            if failures:
                messagebox.showwarning(
                    self.text["batch_save_failed_title"],
                    result_message,
                    parent=self.root,
                )
            else:
                messagebox.showinfo(
                    self.text["save_complete_title"],
                    result_message,
                    parent=self.root,
                )
            return

        messagebox.showinfo(
            self.text["save_complete_title"],
            self.text["eml_save_complete"].format(
                count=saved_count,
                folder=output_dir,
            ),
            parent=self.root,
        )

    def _apply_opened_sheets(self, new_sheets, append, file_path):
        if not new_sheets:
            return

        replace_empty_table = append and self._is_empty_new_table()
        selected_new_sheet = None
        if (
            not append
            or not getattr(self, "sheets", None)
        ):
            if hasattr(self, "clear_table"):
                self.clear_table()
            self.sheets = new_sheets
            self._new_table_placeholders.clear()
            self._sheet_column_widths.clear()
        elif replace_empty_table:
            old_sheet = self.current_sheet
            self.sheets.pop(old_sheet, None)
            self._new_table_placeholders.pop(old_sheet, None)
            self._sheet_column_widths.pop(old_sheet, None)
            for name, sheet_df in new_sheets.items():
                unique_name = self._unique_sheet_name(name)
                self.sheets[unique_name] = sheet_df
                if selected_new_sheet is None:
                    selected_new_sheet = unique_name
        else:
            first_new_df = list(new_sheets.values())[0]
            existing_df = self.sheets[self.current_sheet]
            if self.current_sheet == "EML viestit":
                if getattr(self, "_eml_orientation_transposed", False):
                    transposed_new_df = first_new_df.T.copy().astype(object)
                    transposed_new_df.columns = [
                        str(column_name)
                        for column_name in transposed_new_df.columns
                    ]
                    transposed_new_df.index = [
                        str(index_name)
                        for index_name in transposed_new_df.index
                    ]
                    combined_df = pd.concat(
                        [existing_df, transposed_new_df],
                        axis=1,
                    ).fillna("")
                    used_columns = set()
                    unique_columns = []
                    for column_name in combined_df.columns:
                        unique_name = str(column_name)
                        duplicate_number = 2
                        while unique_name in used_columns:
                            unique_name = f"{column_name} ({duplicate_number})"
                            duplicate_number += 1
                        used_columns.add(unique_name)
                        unique_columns.append(unique_name)
                    combined_df.columns = unique_columns
                else:
                    combined_df = pd.concat(
                        [existing_df, first_new_df],
                        ignore_index=True,
                    ).fillna("")
                combined_df = combined_df.loc[
                    :, ~combined_df.columns.duplicated()
                ].astype(object)
            else:
                combined_df = pd.concat(
                    [existing_df, first_new_df],
                    ignore_index=True,
                ).fillna("")
            self.sheets[self.current_sheet] = combined_df

            for name, df in list(new_sheets.items())[1:]:
                unique_name = self._unique_sheet_name(name)
                self.sheets[unique_name] = df

        sheet_names = list(self.sheets.keys())
        self.sheet_combo["values"] = sheet_names
        if len(sheet_names) > 1:
            self.sheet_combo.configure(state="readonly")
        else:
            self.sheet_combo.configure(state="disabled")

        if not append:
            selected_new_sheet = sheet_names[0]
        elif selected_new_sheet is None and self.current_sheet not in self.sheets:
            selected_new_sheet = sheet_names[0]

        if selected_new_sheet is not None:
            self.current_sheet = selected_new_sheet
            self.sheet_var.set(self.current_sheet)
            self.file_path = file_path
            self.root.title(self.text["window_title"])

        self.df = self.sheets[self.current_sheet]
        self.search_var.set("")
        self.populate_tree(self.df)

    def open_file(self, path=None, append=False):
        if isinstance(path, (list, tuple)):
            eml_paths = list(path)
            if eml_paths:
                try:
                    new_sheets = self._open_eml_sheets(eml_paths)
                    self._apply_opened_sheets(new_sheets, append, eml_paths[0])
                except Exception as e:
                    messagebox.showerror(
                        self.text["error"],
                        f"{self.text['eml_open_failed_title']}:\n{e}",
                    )
            return

        if not path:
            path = filedialog.askopenfilename(
                title=self.text["open_table_title"],
                filetypes=[
                    (self.text["all_supported_filter"], "*.ods *.xlsx *.xml *.json *.txt *.csv *.py *.vcf *.ba2 *.eml"),
                    (self.text["phone_backup_filter"], "*.ba2"),
                    (self.text["open_document_filter"], "*.ods"),
                    (self.text["xlsx_filter"], "*.xlsx"),
                    (self.text["xml_filter"], "*.xml"),
                    (self.text["json_filter"], "*.json"),
                    (self.text["eml_files_filter"], "*.eml"),
                    (self.text["vcard_filter"], "*.vcf"),
                    (self.text["python_filter"], "*.py"),
                    (self.text["text_db_filter"], "*.txt"),
                    (self.text["csv_filter"], "*.csv"),
                    (self.text["all_files_filter"], "*.*")
                ]
            )
        if not path:
            return

        try:
            ext = path.lower()
            has_header = self.has_header_var.get()
            header_arg = 0 if has_header else None
            
            new_sheets = {}

            if ext.endswith(".eml"):
                new_sheets = self._open_eml_sheets([path])

            elif ext.endswith((".vcf", ".ba2")):
                new_sheets = self._open_vcard_sheets(path)

            elif ext.endswith(".json"):
                orient_mode = "records" if has_header else "values"
                df = pd.read_json(path, orient=orient_mode).fillna("")
                if not has_header:
                    df.columns = [f"Sarake {i + 1}" for i in range(len(df.columns))]
                new_sheets["Taulukko 1"] = df

            elif ext.endswith(".py"):
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                start_idx = content.find("[")
                if start_idx == -1:
                    raise ValueError("Tiedostosta ei löytynyt Python-listaa.")
                raw_list = ast.literal_eval(content[start_idx:])

                if not isinstance(raw_list, list) or len(raw_list) == 0:
                    df = pd.DataFrame()
                elif has_header:
                    df = pd.DataFrame(raw_list[1:], columns=raw_list[0]).fillna("")
                else:
                    df = pd.DataFrame(raw_list).fillna("")
                    df.columns = [f"Sarake {i + 1}" for i in range(len(df.columns))]

                new_sheets["Taulukko 1"] = df

            elif ext.endswith(".txt"):
                df = pd.read_csv(path, sep="|", header=header_arg, encoding="utf-8").fillna("")
                if not has_header:
                    df.columns = [f"Sarake {i + 1}" for i in range(len(df.columns))]
                new_sheets["Taulukko 1"] = df

            elif ext.endswith(".csv"):
                df = pd.read_csv(path, sep=";", header=header_arg, encoding="utf-8-sig").fillna("")
                if not has_header:
                    df.columns = [f"Sarake {i + 1}" for i in range(len(df.columns))]
                new_sheets["Taulukko 1"] = df

            elif ext.endswith(".xml"):
                try:
                    # 1. Kokeillaan ensin SMS-varmuuskopion <sms>-tägejä
                    df = pd.read_xml(path, xpath=".//sms", encoding="utf-8", parser="etree")
                except ValueError:
                    try:
                        # 2. Jos <sms>-tägejä ei ole, luetaan tavallisena XML-tiedostona
                        df = pd.read_xml(path, encoding="utf-8", parser="etree")
                    except ValueError:
                        # Jos XML on täysin tyhjä eikä rivejä löydy
                        df = pd.DataFrame()
                except ET.ParseError as e:
                    # Jos XML-tiedosto on korruptoitunut (esim. rikkinäiset erikoismerkit)
                    raise ValueError(f"XML-tiedosto on viallinen tai väärässä muodossa: {e}")

                df = df.fillna("")

                # Valitaan pelkkä 'body'-sarake, jos se löytyy
                #if "body" in df.columns:
                #    df = df[["body"]]
                if not df.empty and not has_header:
                    df.columns = [f"Sarake {i + 1}" for i in range(len(df.columns))]

                new_sheets["Taulukko 1"] = df
            elif ext.endswith(".ods"):
                # Luetaan kaikki LibreOffice Calc -välilehdet.
                raw_sheets = pd.read_excel(
                    path,
                    engine="odf",
                    sheet_name=None,
                    header=header_arg
                )
                self._restore_ods_attachment_links(
                    path,
                    raw_sheets,
                    has_header=has_header,
                )
                for sheet_name, sheet_df in raw_sheets.items():
                    sheet_df = sheet_df.fillna("")
                    if not has_header:
                        sheet_df.columns = [
                            f"Sarake {i + 1}" for i in range(len(sheet_df.columns))
                        ]
                    new_sheets[str(sheet_name)] = sheet_df
            elif ext.endswith(".xlsx"):
                # Luetaan kaikki Excel-välilehdet.
                raw_sheets = pd.read_excel(
                    path,
                    engine="openpyxl",
                    sheet_name=None,
                    header=header_arg
                )
                for sheet_name, sheet_df in raw_sheets.items():
                    sheet_df = sheet_df.fillna("")
                    if not has_header:
                        sheet_df.columns = [
                            f"Sarake {i + 1}" for i in range(len(sheet_df.columns))
                        ]
                    new_sheets[str(sheet_name)] = sheet_df
            else:
                raise ValueError("Tiedostomuotoa ei tueta.")

            for sheet_name, sheet_df in new_sheets.items():
                if str(sheet_name) == "EML viestit":
                    self._normalize_eml_record_names(sheet_df)

            if not new_sheets:
                return

            # Käsitellään vanhat tiedot sen mukaan, lisätäänkö perään (append) vai korvataanko
            replace_empty_table = append and self._is_empty_new_table()
            selected_new_sheet = None
            if (
                not append
                or not getattr(self, "sheets", None)
            ):
                if hasattr(self, "clear_table"):
                    self.clear_table()
                self.sheets = new_sheets
                self._new_table_placeholders.clear()
                self._sheet_column_widths.clear()
            elif replace_empty_table:
                old_sheet = self.current_sheet
                self.sheets.pop(old_sheet, None)
                self._new_table_placeholders.pop(old_sheet, None)
                self._sheet_column_widths.pop(old_sheet, None)
                for name, sheet_df in new_sheets.items():
                    unique_name = self._unique_sheet_name(name)
                    self.sheets[unique_name] = sheet_df
                    if selected_new_sheet is None:
                        selected_new_sheet = unique_name
            else:
                first_new_df = list(new_sheets.values())[0]
                if self.current_sheet == "EML viestit" and ext.endswith(".eml"):
                    existing_df = self.sheets[self.current_sheet]
                    if getattr(self, "_eml_orientation_transposed", False):
                        transposed_new_df = first_new_df.T.copy().astype(object)
                        transposed_new_df.columns = [
                            str(column_name)
                            for column_name in transposed_new_df.columns
                        ]
                        transposed_new_df.index = [
                            str(index_name)
                            for index_name in transposed_new_df.index
                        ]
                        combined_df = pd.concat(
                            [existing_df, transposed_new_df],
                            axis=1,
                        ).fillna("")
                        used_columns = set()
                        unique_columns = []
                        for column_name in combined_df.columns:
                            unique_name = str(column_name)
                            duplicate_number = 2
                            while unique_name in used_columns:
                                unique_name = f"{column_name} ({duplicate_number})"
                                duplicate_number += 1
                            used_columns.add(unique_name)
                            unique_columns.append(unique_name)
                        combined_df.columns = unique_columns
                    else:
                        combined_df = pd.concat(
                            [existing_df, first_new_df],
                            ignore_index=True,
                        ).fillna("")
                else:
                    combined_df = pd.concat(
                        [self.sheets[self.current_sheet], first_new_df],
                        ignore_index=True,
                    ).fillna("")
                
                self.sheets[self.current_sheet] = combined_df
                
                for name, df in list(new_sheets.items())[1:]:
                    unique_name = self._unique_sheet_name(name)
                    self.sheets[unique_name] = df
            
            
            
           
                
                
            # Päivitetään välilehtivalikko
            sheet_names = list(self.sheets.keys())
            self.sheet_combo["values"] = sheet_names
            
            if len(sheet_names) > 1:
                self.sheet_combo.configure(state="readonly")
            else:
                self.sheet_combo.configure(state="disabled")

            if not append:
                selected_new_sheet = sheet_names[0]
            elif selected_new_sheet is None and self.current_sheet not in self.sheets:
                selected_new_sheet = sheet_names[0]

            if selected_new_sheet is not None:
                self.current_sheet = selected_new_sheet
                self.sheet_var.set(self.current_sheet)
                self.file_path = path
                self.root.title(self.text["window_title"])

            self.df = self.sheets[self.current_sheet]
            if self.current_sheet == "EML viestit":
                self._normalize_eml_record_names()
                self.df = self.sheets[self.current_sheet]
            self.search_var.set("")
            self.populate_tree(self.df)

        except Exception as e:
            messagebox.showerror(
                self.text["error"],
                f"{self.text['file_open_failed_title']}:\n{e}",
            )

    def _open_vcard_sheets(self, file_path):
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            raw_text = f.read()

        # Yhdistetään taitetut rivit
        unfolded = raw_text.replace("\r\n ", "").replace("\n ", "").replace("\r\n\t", "").replace("\n\t", "")

        all_contacts = []
        current = None
        in_group_section = False
        current_grp = None
        parsed_groups = []

        for line in unfolded.splitlines():
            line = line.strip()
            if not line:
                continue

            upper_line = line.upper()

            if upper_line == "BEGIN:VCARD":
                current = {
                    "Nimi": "", "Etunimi": "", "Sukunimi": "", "Lempinimi": "",
                    "Puhelin": "",
                    "Sähköposti (työ)": "", "Sähköposti (koti)": "", "Sähköposti": "",
                    "Yritys": "",
                    "Osoite (koti)": "", "Osoite (työ)": "", "Osoite": "",
                    "UID": "", "_groups": []
                }
            elif upper_line == "END:VCARD" and current is not None:
                if not current["Nimi"] and (current["Etunimi"] or current["Sukunimi"]):
                    current["Nimi"] = f"{current['Etunimi']} {current['Sukunimi']}".strip()
                all_contacts.append(current)
                current = None

            elif upper_line == "BEGIN:GROUP":
                in_group_section = True
            elif upper_line == "END:GROUP":
                in_group_section = False
            elif in_group_section and upper_line == "BEGIN:GRP":
                current_grp = {"name": "", "members": []}
            elif in_group_section and upper_line == "END:GRP" and current_grp is not None:
                if current_grp["name"]:
                    parsed_groups.append((current_grp["name"], current_grp["members"]))
                current_grp = None

            elif ":" in line:
                key_part, value = line.split(":", 1)
                key_segments = key_part.split(";")
                prop = key_segments[0].split(".")[-1].upper()
                params_upper = ";".join(key_segments[1:]).upper()
                value = value.strip()

                if current is not None:
                    if prop == "FN":
                        current["Nimi"] = value
                    elif prop == "N":
                        parts = value.split(";")
                        if len(parts) > 0:
                            current["Sukunimi"] = parts[0].strip()
                        if len(parts) > 1:
                            current["Etunimi"] = parts[1].strip()
                    elif prop == "NICKNAME":
                        current["Lempinimi"] = value
                    elif prop == "UID":
                        current["UID"] = value
                    elif prop == "TEL":
                        current["Puhelin"] = f"{current['Puhelin']}, {value}".strip(", ") if current["Puhelin"] else value
                    elif prop == "EMAIL":
                        if "WORK" in params_upper:
                            col = "Sähköposti (työ)"
                        elif "HOME" in params_upper:
                            col = "Sähköposti (koti)"
                        else:
                            col = "Sähköposti"
                        current[col] = f"{current[col]}, {value}".strip(", ") if current[col] else value
                    elif prop == "ORG":
                        current["Yritys"] = value.replace(";", " ").strip()
                    
                    
                    
                    elif prop == "ADR":
                        raw_parts = value.split(";")
                        # Otetaan osat indeksistä 2 eteenpäin (katu, kaupunki, maakunta, postinumero, maa)
                        addr_fields = [p.strip() for p in raw_parts[2:7]]
                        while len(addr_fields) < 5:
                            addr_fields.append("")
                        adr_str = " | ".join(addr_fields) if any(addr_fields) else ""

                    
                        if "WORK" in params_upper:
                            col = "Osoite (työ)"
                        elif "HOME" in params_upper:
                            col = "Osoite (koti)"
                        else:
                            col = "Osoite"
                        current[col] = f"{current[col]}; {adr_str}".strip("; ") if current[col] else adr_str
                    elif prop in ("CATEGORIES", "GROUP", "X-GROUP-MEMBERSHIP"):
                        cats = [c.strip() for c in value.replace(";", ",").split(",") if c.strip()]
                        current["_groups"].extend(cats)

                elif current_grp is not None:
                    if prop == "GN":
                        current_grp["name"] = value
                    elif prop == "MEMBER" and value.isdigit():
                        current_grp["members"].append(int(value))

        for grp_name, member_indices in parsed_groups:
            for idx in member_indices:
                if 0 <= idx < len(all_contacts):
                    if grp_name not in all_contacts[idx]["_groups"]:
                        all_contacts[idx]["_groups"].append(grp_name)

        if not all_contacts:
            return {"Yhteystiedot": pd.DataFrame()}

        categorized_contacts = {}
        for contact in all_contacts:
            groups = contact.pop("_groups") or ["Luokittelematon"]
            for grp in groups:
                sheet_name = grp[:31]
                categorized_contacts.setdefault(sheet_name, []).append(contact.copy())

        sheets_dict = {}
        for sheet_name, contact_list in categorized_contacts.items():
            df = pd.DataFrame(contact_list).fillna("")
            df = df.loc[:, (df != "").any(axis=0)]
            sheets_dict[sheet_name] = df.astype(object)

        return sheets_dict


    def populate_tree(self, data):
        self.tree.delete(*self.tree.get_children())
        columns = list(data.columns)
        self.tree["columns"] = columns

        for col in columns:
            heading_text = str(col)
            if getattr(self, "selected_column", None) == col:
                heading_text = f"▶ {heading_text}"
            self.tree.heading(
                col,
                text=heading_text,
            )
            self._fit_column_width(col, data=data)

        self.tree.tag_configure("oddrow", background="#f6f8fa")
        self.tree.tag_configure("evenrow", background="#ffffff")

        for i, (idx, row) in enumerate(data.iterrows()):
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            display_values = list(row)
            if getattr(self, "_eml_orientation_transposed", False):
                if str(idx) == "Liitteet":
                    display_values = [
                        "\n".join(
                            Path(path.strip()).name
                            for path in str(value or "").split(";")
                            if path.strip()
                        )
                        for value in row
                    ]
            elif "Liitteet" in data.columns:
                attachment_column_index = list(data.columns).index("Liitteet")
                attachment_value = row.get("Liitteet", "")
                display_values[attachment_column_index] = "\n".join(
                    Path(path.strip()).name
                    for path in str(attachment_value or "").split(";")
                    if path.strip()
                )
            self.tree.insert(
                "",
                tk.END,
                iid=str(idx),
                values=display_values,
                tags=(tag,),
            )

        self._apply_sheet_column_widths()
        self._update_row_numbers()
        self._highlight_selected_column()
        self._update_table_buttons()
        self.root.after(20, self._update_grid_lines)

    
    
    def filter_data(self, *args):
        # Tarkistetaan sarakkeet (len(self.df.columns)), jotta taulukko tyhjenee oikein, jos kaikki sarakkeet poistetaan
        if len(self.df.columns) == 0:
            self.populate_tree(self.df)
            return

        query = self.search_var.get().lower()
        if not query:
            self.populate_tree(self.df)
            return

        mask = self.df.apply(lambda row: row.astype(str).str.lower().str.contains(query, regex=False).any(), axis=1)
        self.populate_tree(self.df[mask])

    def _resolve_dataframe_row_id(self, row_id):
        row_text = str(row_id)
        if row_text.isdigit():
            integer_row_id = int(row_text)
            if integer_row_id in self.df.index:
                return integer_row_id

        for index_value in self.df.index:
            if str(index_value) == row_text:
                return index_value

        return row_id

    def on_double_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell":
            return

        row_id = self.tree.identify_row(event.y)
        col_id = self.tree.identify_column(event.x)
        if not row_id or not col_id:
            return

        col_idx = int(col_id.replace("#", "")) - 1
        col_name = str(self.df.columns[col_idx])
        col_lower = col_name.lower()
        current_value = str(self.tree.item(row_id, "values")[col_idx])

        if self.current_sheet == "EML viestit":
            is_transposed_attachment = (
                getattr(self, "_eml_orientation_transposed", False)
                and str(row_id) == "Liitteet"
            )
            is_normal_attachment = (
                not getattr(self, "_eml_orientation_transposed", False)
                and col_name == "Liitteet"
            )
            if is_transposed_attachment or is_normal_attachment:
                if is_transposed_attachment:
                    attachment_value = str(
                        self.df.at["Liitteet", col_name]
                        if "Liitteet" in self.df.index
                        and col_name in self.df.columns
                        else ""
                    )
                else:
                    data_row_id = self._resolve_dataframe_row_id(row_id)
                    attachment_value = str(
                        self.df.at[data_row_id, "Liitteet"]
                        if "Liitteet" in self.df.columns
                        and data_row_id in self.df.index
                        else ""
                    )
                self._open_eml_attachment(attachment_value)
                return

        # Avataan yhdistetty koti + työ -ponnahdusikkuna osoitteille ja sähköposteille
        if "osoite" in col_lower or "address" in col_lower:
            self._open_address_dialog(row_id, col_name)
            return

        if "sähköposti" in col_lower or "email" in col_lower:
            self._open_email_dialog(row_id, col_name)
            return

        # Muiden sarakkeiden suora muokkaus solussa
        x, y, width, height = self.tree.bbox(row_id, col_id)
        entry = ttk.Entry(self.tree)
        entry.place(x=x, y=y, width=width, height=height)
        entry.insert(0, current_value)
        entry.select_range(0, tk.END)
        entry.focus()

        def save_edit(event=None):
            if not entry.winfo_exists():
                return
            self._update_cell_value(row_id, col_idx, entry.get())
            entry.destroy()

        entry.bind("<Return>", save_edit)
        entry.bind("<FocusOut>", save_edit)
        entry.bind("<Escape>", lambda e: entry.destroy())

    def _apply_row_updates(self, row_id, updates):
        """Tallentaa useamman sarakkeen muutokset kerralla samalle riville."""
        target_idx = self._resolve_dataframe_row_id(row_id)
        added_new_col = False

        for col_name, new_val in updates.items():
            if col_name not in self.df.columns:
                if not new_val:
                    continue  # Ei luoda tyhjää uutta saraketta turhaan
                self.df[col_name] = ""
                added_new_col = True

            self.df[col_name] = self.df[col_name].astype(object)
            self.df.at[target_idx, col_name] = new_val

        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        if added_new_col:
            self.filter_data()
        else:
            values = list(self.tree.item(row_id, "values"))
            for col_name, new_val in updates.items():
                if col_name in self.df.columns:
                    c_idx = list(self.df.columns).index(col_name)
                    values[c_idx] = new_val
                    self._fit_column_width(col_name)
            self.tree.item(row_id, values=values)

    def _open_address_dialog(self, row_id, clicked_col):
        target_idx = self._resolve_dataframe_row_id(row_id)

        # Määritetään näytettävät osoiteryhmät (Koti ja Työ aina mukana, Muu jos sarake on olemassa)
        sections = [
            (self.text["address_home"], "Osoite (koti)"),
            (self.text["address_work"], "Osoite (työ)"),
        ]
        if "Osoite" in self.df.columns or clicked_col == "Osoite":
            sections.append((self.text["address_other"], "Osoite"))

        dialog = tk.Toplevel(self.root)
        dialog.title(self.text["dialog_address_title"])
        dialog.geometry(f"{370 * len(sections)}x330")
        dialog.transient(self.root)
        dialog.grab_set()

        container = ttk.Frame(dialog, padding=10)
        container.pack(fill=tk.BOTH, expand=True)

        fields = [
            self.text["street"],
            self.text["city"],
            self.text["state"],
            self.text["postal_code"],
            self.text["country"],
        ]
        section_savers = []

        def parse_parts(adr_str):
            parts = [p.strip() for p in adr_str.split("|")]
            if len(parts) == 1 and parts[0]:
                return [parts[0], "", "", "", ""]
            while len(parts) < 5:
                parts.append("")
            return parts[:5]

        for col_pos, (title, col_name) in enumerate(sections):
            current_value = str(self.df.at[target_idx, col_name]) if col_name in self.df.columns else ""
            raw_addresses = [a.strip() for a in current_value.split(";") if a.strip()] or [""]
            addr_list = [parse_parts(a) for a in raw_addresses]
            current_idx = [0]

            group = ttk.LabelFrame(container, text=f" {title} ({col_name}) ", padding=10)
            group.grid(row=0, column=col_pos, sticky="nsew", padx=6)
            container.columnconfigure(col_pos, weight=1)

            nav_frame = ttk.Frame(group)
            nav_frame.pack(fill=tk.X, pady=(0, 8))

            addr_combo = ttk.Combobox(nav_frame, state="readonly", width=12)
            addr_combo.pack(side=tk.LEFT)

            form_frame = ttk.Frame(group)
            form_frame.pack(fill=tk.BOTH, expand=True)
            entries = []

            for i, label_text in enumerate(fields):
                ttk.Label(form_frame, text=label_text).grid(row=i, column=0, sticky=tk.W, pady=3)
                ent = ttk.Entry(form_frame, width=24)
                ent.grid(row=i, column=1, sticky=tk.EW, padx=(8, 0), pady=3)
                entries.append(ent)
            form_frame.columnconfigure(1, weight=1)

            def make_handlers(a_list, c_idx, combo, ents, c_name):
                def save_current():
                    a_list[c_idx[0]] = [e.get().strip() for e in ents]

                def load_fields(idx):
                    c_idx[0] = idx
                    for e, val in zip(ents, a_list[idx]):
                        e.delete(0, tk.END)
                        e.insert(0, val)
                    combo["values"] = [
                        self.text["address_item"].format(number=i + 1)
                        for i in range(len(a_list))
                    ]
                    combo.current(idx)

                def on_combo(event):
                    save_current()
                    load_fields(combo.current())

                def add_addr():
                    save_current()
                    a_list.append(["", "", "", "", ""])
                    load_fields(len(a_list) - 1)

                def del_addr():
                    if len(a_list) <= 1:
                        for e in ents:
                            e.delete(0, tk.END)
                        a_list[0] = ["", "", "", "", ""]
                        return
                    a_list.pop(c_idx[0])
                    load_fields(max(0, c_idx[0] - 1))

                def get_formatted():
                    save_current()
                    formatted = [" | ".join(p) for p in a_list if any(p)]
                    return c_name, "; ".join(formatted)

                combo.bind("<<ComboboxSelected>>", on_combo)
                ttk.Button(nav_frame, text=self.text["new"], width=7, command=add_addr).pack(side=tk.LEFT, padx=(6, 2))
                ttk.Button(nav_frame, text=self.text["remove"], width=7, command=del_addr).pack(side=tk.LEFT)
                load_fields(0)
                if c_name == clicked_col:
                    ents[0].focus()
                return get_formatted

            section_savers.append(
                make_handlers(addr_list, current_idx, addr_combo, entries, col_name)
            )

        def on_save():
            updates = dict(saver() for saver in section_savers)
            self._apply_row_updates(row_id, updates)
            dialog.destroy()

        btn_frame = ttk.Frame(dialog, padding=(15, 5, 15, 12))
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text=self.text["save_all"], command=on_save).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(btn_frame, text=self.text["cancel"], command=dialog.destroy).pack(side=tk.RIGHT)

        dialog.bind("<Return>", lambda e: on_save())
        dialog.bind("<Escape>", lambda e: dialog.destroy())
    
    
    def on_double_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell":
            return

        row_id = self.tree.identify_row(event.y)
        col_id = self.tree.identify_column(event.x)
        if not row_id or not col_id:
            return

        col_idx = int(col_id.replace("#", "")) - 1
        col_name = str(self.df.columns[col_idx])
        col_lower = col_name.lower()
        current_value = str(self.tree.item(row_id, "values")[col_idx])

        # Avataan yhdistetty koti + työ -ponnahdusikkuna osoitteille ja sähköposteille
        if "osoite" in col_lower or "address" in col_lower:
            current_value = self.tree.set(row_id, col_name)
            self._open_address_dialog(row_id, col_id, col_name, current_value)
            return

        if "sähköposti" in col_lower or "email" in col_lower:
            current_value = self.tree.set(row_id, col_name, current_value)
            self._open_email_dialog(row_id, col_name)
            return

        # Muiden sarakkeiden suora muokkaus solussa
        x, y, width, height = self.tree.bbox(row_id, col_id)
        entry = ttk.Entry(self.tree)
        entry.place(x=x, y=y, width=width, height=height)
        entry.insert(0, current_value)
        entry.select_range(0, tk.END)
        entry.focus()

        def save_edit(event=None):
            if not entry.winfo_exists():
                return
            self._update_cell_value(row_id, col_idx, entry.get())
            entry.destroy()

        entry.bind("<Return>", save_edit)
        entry.bind("<FocusOut>", save_edit)
        entry.bind("<Escape>", lambda e: entry.destroy())

    def _apply_row_updates(self, row_id, updates):
        """Tallentaa useamman sarakkeen muutokset kerralla samalle riville."""
        target_idx = self._resolve_dataframe_row_id(row_id)
        added_new_col = False

        for col_name, new_val in updates.items():
            if col_name not in self.df.columns:
                if not new_val:
                    continue  # Ei luoda tyhjää uutta saraketta turhaan
                self.df[col_name] = ""
                added_new_col = True

            self.df[col_name] = self.df[col_name].astype(object)
            self.df.at[target_idx, col_name] = new_val

        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        if added_new_col:
            self.filter_data()
        else:
            values = list(self.tree.item(row_id, "values"))
            for col_name, new_val in updates.items():
                if col_name in self.df.columns:
                    c_idx = list(self.df.columns).index(col_name)
                    values[c_idx] = new_val
                    self._fit_column_width(col_name)
            self.tree.item(row_id, values=values)

    def _open_address_dialog(self, row_id, clicked_col):
        target_idx = self._resolve_dataframe_row_id(row_id)

        # Määritetään näytettävät osoiteryhmät (Koti ja Työ aina mukana, Muu jos sarake on olemassa)
        sections = [
            (self.text["address_home"], "Osoite (koti)"),
            (self.text["address_work"], "Osoite (työ)"),
        ]
        if "Osoite" in self.df.columns or clicked_col == "Osoite":
            sections.append((self.text["address_other"], "Osoite"))

        dialog = tk.Toplevel(self.root)
        dialog.title(self.text["dialog_address_title"])
        dialog.geometry(f"{370 * len(sections)}x330")
        dialog.transient(self.root)
        dialog.grab_set()

        container = ttk.Frame(dialog, padding=10)
        container.pack(fill=tk.BOTH, expand=True)

        fields = [
            self.text["street"],
            self.text["city"],
            self.text["state"],
            self.text["postal_code"],
            self.text["country"],
        ]
        section_savers = []

        def parse_parts(adr_str):
            parts = [p.strip() for p in adr_str.split("|")]
            if len(parts) == 1 and parts[0]:
                return [parts[0], "", "", "", ""]
            while len(parts) < 5:
                parts.append("")
            return parts[:5]

        for col_pos, (title, col_name) in enumerate(sections):
            current_value = str(self.df.at[target_idx, col_name]) if col_name in self.df.columns else ""
            raw_addresses = [a.strip() for a in current_value.split(";") if a.strip()] or [""]
            addr_list = [parse_parts(a) for a in raw_addresses]
            current_idx = [0]

            group = ttk.LabelFrame(container, text=f" {title} ({col_name}) ", padding=10)
            group.grid(row=0, column=col_pos, sticky="nsew", padx=6)
            container.columnconfigure(col_pos, weight=1)

            nav_frame = ttk.Frame(group)
            nav_frame.pack(fill=tk.X, pady=(0, 8))

            addr_combo = ttk.Combobox(nav_frame, state="readonly", width=12)
            addr_combo.pack(side=tk.LEFT)

            form_frame = ttk.Frame(group)
            form_frame.pack(fill=tk.BOTH, expand=True)
            entries = []

            for i, label_text in enumerate(fields):
                ttk.Label(form_frame, text=label_text).grid(row=i, column=0, sticky=tk.W, pady=3)
                ent = ttk.Entry(form_frame, width=24)
                ent.grid(row=i, column=1, sticky=tk.EW, padx=(8, 0), pady=3)
                entries.append(ent)
            form_frame.columnconfigure(1, weight=1)

            def make_handlers(a_list, c_idx, combo, ents, c_name):
                def save_current():
                    a_list[c_idx[0]] = [e.get().strip() for e in ents]

                def load_fields(idx):
                    c_idx[0] = idx
                    for e, val in zip(ents, a_list[idx]):
                        e.delete(0, tk.END)
                        e.insert(0, val)
                    combo["values"] = [
                        self.text["address_item"].format(number=i + 1)
                        for i in range(len(a_list))
                    ]
                    combo.current(idx)

                def on_combo(event):
                    save_current()
                    load_fields(combo.current())

                def add_addr():
                    save_current()
                    a_list.append(["", "", "", "", ""])
                    load_fields(len(a_list) - 1)

                def del_addr():
                    if len(a_list) <= 1:
                        for e in ents:
                            e.delete(0, tk.END)
                        a_list[0] = ["", "", "", "", ""]
                        return
                    a_list.pop(c_idx[0])
                    load_fields(max(0, c_idx[0] - 1))

                def get_formatted():
                    save_current()
                    formatted = [" | ".join(p) for p in a_list if any(p)]
                    return c_name, "; ".join(formatted)

                combo.bind("<<ComboboxSelected>>", on_combo)
                ttk.Button(nav_frame, text=self.text["new"], width=7, command=add_addr).pack(side=tk.LEFT, padx=(6, 2))
                ttk.Button(nav_frame, text=self.text["remove"], width=7, command=del_addr).pack(side=tk.LEFT)
                load_fields(0)
                if c_name == clicked_col:
                    ents[0].focus()
                return get_formatted

            section_savers.append(
                make_handlers(addr_list, current_idx, addr_combo, entries, col_name)
            )

        def on_save():
            updates = dict(saver() for saver in section_savers)
            self._apply_row_updates(row_id, updates)
            dialog.destroy()

        btn_frame = ttk.Frame(dialog, padding=(15, 5, 15, 12))
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text=self.text["save_all"], command=on_save).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(btn_frame, text=self.text["cancel"], command=dialog.destroy).pack(side=tk.RIGHT)

        dialog.bind("<Return>", lambda e: on_save())
        dialog.bind("<Escape>", lambda e: dialog.destroy())



    def _update_cell_value(self, row_id, col_idx, new_val):
        values = list(self.tree.item(row_id, "values"))
        values[col_idx] = new_val
        self.tree.item(row_id, values=values)

        target_idx = self._resolve_dataframe_row_id(row_id)
        col_name = self.df.columns[col_idx]

        self.df[col_name] = self.df[col_name].astype(object)
        self.df.at[target_idx, col_name] = new_val
        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        self._fit_column_width(col_name)

    def _open_address_dialog(self, row_id, col_idx, col_name, current_value):
        dialog = tk.Toplevel(self.root)
        dialog.title(self.text["edit_column_title"].format(column=col_name))
        dialog.geometry("430x310")
        dialog.transient(self.root)
        dialog.grab_set()

        # Pilkotaan mahdolliset useammat osoitteet (erotin ';')
        raw_addresses = [a.strip() for a in current_value.split(";") if a.strip()]
        if not raw_addresses:
            raw_addresses = [""]

        def parse_parts(adr_str):
            parts = [p.strip() for p in adr_str.split("|")]
            if len(parts) == 1 and parts[0]:
                return [parts[0], "", "", "", ""]
            while len(parts) < 5:
                parts.append("")
            return parts[:5]

        addr_list = [parse_parts(a) for a in raw_addresses]
        current_idx = [0]

        # Yläpalkki useamman osoitteen valintaan
        nav_frame = ttk.Frame(dialog, padding=(15, 10, 15, 5))
        nav_frame.pack(fill=tk.X)

        addr_combo = ttk.Combobox(nav_frame, state="readonly", width=22)
        addr_combo.pack(side=tk.LEFT)

        fields = [
            self.text["street"],
            self.text["city"],
            self.text["state"],
            self.text["postal_code"],
            self.text["country"],
        ]
        entries = []

        form_frame = ttk.Frame(dialog, padding=(15, 5, 15, 10))
        form_frame.pack(fill=tk.BOTH, expand=True)

        for i, label_text in enumerate(fields):
            ttk.Label(form_frame, text=label_text).grid(row=i, column=0, sticky=tk.W, pady=4)
            ent = ttk.Entry(form_frame, width=32)
            ent.grid(row=i, column=1, sticky=tk.EW, padx=(10, 0), pady=4)
            entries.append(ent)
        form_frame.columnconfigure(1, weight=1)

        def save_current_fields():
            addr_list[current_idx[0]] = [ent.get().strip() for ent in entries]

        def load_fields(idx):
            current_idx[0] = idx
            values = addr_list[idx]
            for ent, val in zip(entries, values):
                ent.delete(0, tk.END)
                ent.insert(0, val)
            addr_combo["values"] = [
                self.text["address_item"].format(number=i + 1)
                for i in range(len(addr_list))
            ]
            addr_combo.current(idx)

        def on_combo_change(event):
            save_current_fields()
            load_fields(addr_combo.current())

        def add_address():
            save_current_fields()
            addr_list.append(["", "", "", "", ""])
            load_fields(len(addr_list) - 1)

        def remove_address():
            if len(addr_list) <= 1:
                for ent in entries:
                    ent.delete(0, tk.END)
                addr_list[0] = ["", "", "", "", ""]
                return
            addr_list.pop(current_idx[0])
            load_fields(max(0, current_idx[0] - 1))

        addr_combo.bind("<<ComboboxSelected>>", on_combo_change)
        ttk.Button(nav_frame, text=self.text["add_address"], command=add_address).pack(side=tk.LEFT, padx=(8, 4))
        ttk.Button(nav_frame, text=self.text["remove"], command=remove_address).pack(side=tk.LEFT)

        def on_save():
            save_current_fields()
            formatted_addresses = []
            for parts in addr_list:
                if any(parts):
                    # Säilytetään 5-osainen rakenne vCard-tallennusta varten
                    formatted_addresses.append(" | ".join(parts))
            final_str = "; ".join(formatted_addresses)
            self._update_cell_value(row_id, col_idx, final_str)
            dialog.destroy()

        btn_frame = ttk.Frame(dialog, padding=(15, 5, 15, 15))
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text=self.text["save"], command=on_save).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(btn_frame, text=self.text["cancel"], command=dialog.destroy).pack(side=tk.RIGHT)

        load_fields(0)
        entries[0].focus()
        dialog.bind("<Return>", lambda e: on_save())
        dialog.bind("<Escape>", lambda e: dialog.destroy())

    def _open_email_dialog(self, row_id, clicked_col):
        row_id_str = str(row_id)
        target_idx = self._resolve_dataframe_row_id(row_id)

        sections = [
            (self.text["email_home"], "Sähköposti (koti)"),
            (self.text["email_work"], "Sähköposti (työ)"),
        ]
        if "Sähköposti" in self.df.columns or clicked_col == "Sähköposti":
            sections.append((self.text["email_other"], "Sähköposti"))

        dialog = tk.Toplevel(self.root)
        dialog.title(self.text["dialog_email_title"])
        dialog.geometry(f"{340 * len(sections)}x320")
        dialog.transient(self.root)
        dialog.grab_set()

        container = ttk.Frame(dialog, padding=10)
        container.pack(fill=tk.BOTH, expand=True)
        container.rowconfigure(0, weight=1)

        def make_email_section(grp, l_frame, c_name, init_val):
            e_rows = []

            def add_row(val=""):
                row_f = ttk.Frame(l_frame)
                row_f.pack(fill=tk.X, pady=3)
                ent = ttk.Entry(row_f)
                ent.pack(side=tk.LEFT, fill=tk.X, expand=True)
                ent.insert(0, val)

                def remove_this():
                    row_f.destroy()
                    e_rows.remove(ent)

                ttk.Button(row_f, text=self.text["remove"], width=7, command=remove_this).pack(side=tk.LEFT, padx=(5, 0))
                e_rows.append(ent)
                return ent

            existing = [e.strip() for e in init_val.split(",") if e.strip()]
            first_ent = None
            if existing:
                for i, em in enumerate(existing):
                    ent = add_row(em)
                    if i == 0:
                        first_ent = ent
            else:
                first_ent = add_row("")

            if c_name == clicked_col and first_ent:
                first_ent.focus()

            ttk.Button(
                grp,
                text=self.text["add_email"],
                command=lambda: add_row("").focus()
            ).pack(anchor=tk.W, pady=(8, 0))

            def get_formatted():
                cleaned = [e.get().strip() for e in e_rows if e.get().strip()]
                return c_name, ", ".join(cleaned)

            return get_formatted

        # Luodaan osiot silmukassa
        section_savers = []
        for col_pos, (title, col_name) in enumerate(sections):
            current_value = str(self.df.at[target_idx, col_name]) if col_name in self.df.columns else ""
            if current_value.lower() == "nan":
                current_value = ""

            group = ttk.LabelFrame(container, text=f" {title} ({col_name}) ", padding=10)
            group.grid(row=0, column=col_pos, sticky="nsew", padx=6)
            container.columnconfigure(col_pos, weight=1)

            list_frame = ttk.Frame(group)
            list_frame.pack(fill=tk.BOTH, expand=True)

            saver = make_email_section(group, list_frame, col_name, current_value)
            section_savers.append(saver)

        def save_and_close():
            updates = {get_data()[0]: get_data()[1] for get_data in section_savers}
            self._apply_row_updates(row_id, updates)
            dialog.destroy()

        btn_frame = ttk.Frame(dialog, padding=(10, 0, 10, 10))
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text=self.text["save"], command=save_and_close).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(btn_frame, text=self.text["cancel"], command=dialog.destroy).pack(side=tk.RIGHT)


    '''
    def on_save():
        updates = dict(saver() for saver in section_savers)
        self._apply_row_updates(row_id, updates)
        dialog.destroy()

        btn_frame = ttk.Frame(dialog, padding=(15, 5, 15, 12))
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text=self.text["save_all"], command=on_save).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(btn_frame, text=self.text["cancel"], command=dialog.destroy).pack(side=tk.RIGHT)

        dialog.bind("<Return>", lambda e: on_save())
        dialog.bind("<Escape>", lambda e: dialog.destroy())

    '''
    def on_right_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region == "heading":
            col_id = self.tree.identify_column(event.x)
            col_idx = int(col_id.replace("#", "")) - 1
            
            if 0 <= col_idx < len(self.df.columns):
                col_name = self.df.columns[col_idx]
                insert_at = (
                    self.selected_column
                    if self.selected_column in self.df.columns
                    else col_name
                )
                
                menu = tk.Menu(self.root, tearoff=0)
                menu.add_command(
                    label=self.text["column_insert"].format(column=insert_at),
                    command=lambda c=insert_at: self.add_empty_column(at_column=c)
                )
                menu.add_separator()
                menu.add_command(
                    label=self.text["column_sort_asc"].format(column=col_name),
                    command=lambda: self._sort_by_column(col_name, descending=False)
                )
                menu.add_command(
                    label=self.text["column_sort_desc"].format(column=col_name),
                    command=lambda: self._sort_by_column(col_name, descending=True)
                )
                menu.add_command(
                    label=self.text["date_sort_asc"],
                    command=lambda c=col_name: self._sort_by_date_column(
                        c,
                        descending=False,
                    ),
                )
                menu.add_command(
                    label=self.text["date_sort_desc"],
                    command=lambda c=col_name: self._sort_by_date_column(
                        c,
                        descending=True,
                    ),
                )
                menu.add_separator()
                menu.add_command(
                    label=self.text["column_delete"].format(column=col_name),
                    command=lambda: self.delete_column(col_name)
                )
                menu.tk_popup(event.x_root, event.y_root)
        elif region in ("cell", "tree"):
            row_id = self.tree.identify_row(event.y)
            if not row_id:
                return

            self.tree.selection_set(row_id)
            col_id = self.tree.identify_column(event.x)
            col_idx = int(col_id.replace("#", "")) - 1
            col_name = (
                str(self.df.columns[col_idx])
                if 0 <= col_idx < len(self.df.columns)
                else ""
            )
            if self.current_sheet == "EML viestit":
                if getattr(self, "_eml_orientation_transposed", False):
                    data_row_id = self._resolve_dataframe_row_id(row_id)
                    attachment_value = (
                        str(self.df.at[data_row_id, col_name])
                        if str(data_row_id) == "Liitteet"
                        else ""
                    )
                else:
                    data_row_id = self._resolve_dataframe_row_id(row_id)
                    attachment_value = (
                        str(self.df.at[data_row_id, "Liitteet"])
                        if col_name == "Liitteet"
                        and "Liitteet" in self.df.columns
                        and data_row_id in self.df.index
                        else ""
                    )
                if attachment_value:
                    menu = tk.Menu(self.root, tearoff=0)
                    attachment_paths = [
                        path.strip()
                        for path in attachment_value.split(";")
                        if path.strip()
                    ]
                    for attachment_path in attachment_paths:
                        existing_path = Path(attachment_path)
                        if existing_path.exists():
                            menu.add_command(
                                label=(
                                    f"{self.text['open_attachment']} "
                                    f"{existing_path.name}"
                                ),
                                command=lambda path=attachment_path: (
                                    self._open_one_eml_attachment(path)
                                ),
                            )
                            menu.add_command(
                                label=(
                                    f"{self.text['show_attachment_in_explorer']} "
                                    f"{existing_path.name}"
                                ),
                                command=lambda path=attachment_path: (
                                    self._show_one_eml_attachment_in_explorer(path)
                                ),
                            )
                    menu.tk_popup(event.x_root, event.y_root)
                    return

            if region != "tree":
                return

            menu = tk.Menu(self.root, tearoff=0)
            menu.add_command(
                label=self.text["add_row_here"],
                command=self.add_empty_row,
            )
            menu.add_command(
                label=self.text["delete_row"],
                command=lambda: self.delete_row(row_id),
            )
            target_sheets = [
                sheet_name
                for sheet_name in self.sheets
                if sheet_name != self.current_sheet
            ]
            if target_sheets:
                menu.add_separator()
                copy_menu = tk.Menu(menu, tearoff=0)
                for sheet_name in target_sheets:
                    copy_menu.add_command(
                        label=sheet_name,
                        command=lambda target=sheet_name, rid=row_id: (
                            self.copy_row_to_table(rid, target)
                        ),
                    )
                menu.add_cascade(
                    label=self.text["copy_row_to_table"],
                    menu=copy_menu,
                )
            menu.tk_popup(event.x_root, event.y_root)

    def delete_column(self, col_name):
        if col_name not in self.df.columns:
            return

        confirm = messagebox.askyesno(
            self.text["delete_column_title"],
            self.text["delete_column_confirm"].format(column=col_name),
        )

        if confirm:
            self.df.drop(columns=[col_name], inplace=True)
            if (
                self.current_sheet == "EML viestit"
                and getattr(self, "_eml_orientation_transposed", False)
            ):
                self._normalize_eml_record_names()
            if self.current_sheet in self.sheets:
                self.sheets[self.current_sheet] = self.df
            self.filter_data()

    def _get_export_df(self):
        """Palauttaa DataFramena vain ne rivit, jotka ovat parhaillaan näkyvissä (haetut)."""
        # Vaihtoehto A: Jos käytät erillistä filtered_df-muuttujaa hakua varten
        if hasattr(self, "filtered_df") and self.filtered_df is not None:
            return self.filtered_df.copy()

        # Vaihtoehto B: Jos käytät Tkinterin ttk.Treeview-komponenttia (esim. self.tree)
        if hasattr(self, "tree"):
            visible_rows = [self.tree.item(item)["values"] for item in self.tree.get_children()]
            columns = list(self.df.columns) if self.df is not None else self.tree["columns"]
            return pd.DataFrame(visible_rows, columns=columns)

        # Oletus: palautetaan koko aktiivinen taulukko
        return self.df.copy() if self.df is not None else pd.DataFrame()

    def save_file(self):
        # Haetaan vain parhaillaan näkyvät (suodatetut) rivit
        export_df = self._get_export_df()

        search_active = bool(
            getattr(self, "search_var", None)
            and self.search_var.get().strip()
        )

        if self.current_sheet and self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        if search_active:
            if export_df is None or export_df.empty:
                messagebox.showwarning(
                    self.text["attention"],
                    self.text["no_data"],
                )
                return
        elif not getattr(self, "sheets", None):
            messagebox.showwarning(
                self.text["attention"],
                self.text["no_data"],
            )
            return

        # Kysytään vahvistus, jos suodatus on päällä (näkyvissä vähemmän rivejä kuin koko taulukossa)
        if getattr(self, "current_sheet", None) == "EML viestit":
            is_filtered = (
                self.search_var.get().strip() != ""
                and len(export_df) < len(self.df)
            )
        else:
            is_filtered = self.df is not None and len(export_df) < len(self.df)
        if is_filtered:
            if getattr(self, "current_sheet", None) == "EML viestit":
                filter_message = (
                    self.text["save_filtered_eml"].format(
                        count=len(export_df),
                        total=len(self.df),
                    )
                )
            else:
                filter_message = (
                    self.text["save_filtered_rows"].format(
                        count=len(export_df),
                        total=len(self.df),
                    )
                )
            ok = messagebox.askyesno(
                self.text["search_active_title"],
                filter_message,
            )
            if not ok:
                return

        selected_filter = tk.StringVar()
        file_path = filedialog.asksaveasfilename(
            title=self.text["save_searched_title"],
            defaultextension=".ods",
            typevariable=selected_filter,
            filetypes=[
                (f"{self.text['ods_filter']} (*.ods)", "*.ods"),
                (f"{self.text['xlsx_filter']} (*.xlsx)", "*.xlsx"),
                (f"{self.text['phone_backup_filter']} (*.ba2)", "*.ba2"),
                (f"{self.text['vcard3_filter']} (*.vcf)", "*.vcf"),
                (f"{self.text['vcard4_filter']} (*.vcf)", "*.vcf"),
                (f"{self.text['python_filter']} (*.py)", "*.py"),
                (self.text["text_db_filter"], "*.txt"),
                (self.text["csv_semicolon_filter"], "*.csv"),
                (self.text["json_save_filter"], "*.json"),
                (f"{self.text['xml_save_filter']} (*.xml)", "*.xml"),
                (self.text["all_files_filter"], "*.*")
            ]
        )

        if not file_path:
            return

        try:
            ext = file_path.lower()
            include_header = self.has_header_var.get()
            if getattr(self, "current_sheet", None) == "EML viestit":
                include_header = True

            # Varoitus, jos suodatus on päällä ja käyttäjä tallentaa monivälilehtiseen muotoon
            ''''
            if len(self.sheets) > 1 and ext.endswith((".xlsx", ".ods")):
                ok = messagebox.askyesno(
                    self.text["attention"],
                    self.text["save_other_sheets_warning"],
                )
                if not ok:
                    return
            '''
            if ext.endswith((".vcf", ".ba2")):
                if ext.endswith(".ba2"):
                    vcard_ver = "2.1"
                else:
                    filter_text = selected_filter.get()
                    if "4.0" in filter_text:
                        vcard_ver = "4.0"
                    elif "3.0" in filter_text:
                        vcard_ver = "3.0"
                    else:
                        is_v4 = messagebox.askyesno(
                            self.text["vcard_version_title"],
                            self.text["vcard_version_prompt"],
                        )
                        vcard_ver = "4.0" if is_v4 else "3.0"
                # Huom: Välitä export_df metodille, jos se tukee sitä, tai päivitä tilapäisesti
                self._save_as_vcard(file_path, version=vcard_ver, df=export_df)

            elif ext.endswith(".py"):
                data_list = export_df.values.tolist()
                if include_header:
                    data_list.insert(0, export_df.columns.tolist())

                with open(file_path, "w", encoding="utf-8") as f:
                    f.write("# Automaattisesti tallennettu taulukko Python-listana\n")
                    f.write("data = " + pprint.pformat(data_list, indent=4, width=100) + "\n")

            elif ext.endswith(".txt"):
                export_df.to_csv(file_path, sep="|", index=False, header=include_header, encoding="utf-8")

            elif ext.endswith(".json"):
                orient_mode = "records" if include_header else "values"
                export_df.to_json(file_path, orient=orient_mode, force_ascii=False, indent=4)

            elif ext.endswith(".xml"):
                xml_df = export_df.copy()
                if include_header:
                    cleaned_cols = []
                    used_cols = set()
                    for i, col in enumerate(xml_df.columns):
                        clean = re.sub(r'\W+', '_', str(col)).strip('_') or f"sarake_{i+1}"
                        if clean.isdigit():
                            clean = f"col_{clean}"
                        orig = clean
                        counter = 1
                        while clean in used_cols:
                            clean = f"{orig}_{counter}"
                            counter += 1
                        used_cols.add(clean)
                        cleaned_cols.append(clean)
                    xml_df.columns = cleaned_cols
                else:
                    xml_df.columns = [f"sarake_{i+1}" for i in range(len(xml_df.columns))]

                xml_df.to_xml(
                    file_path,
                    index=False,
                    root_name="taulukko",
                    row_name="rivi",
                    xml_declaration=True,
                    encoding="utf-8",
                    parser="etree"
                )

            elif ext.endswith(".csv"):
                export_df.to_csv(file_path, sep=";", index=False, header=include_header, encoding="utf-8-sig")

            elif ext.endswith((".xlsx", ".ods")):
                engine = "openpyxl" if ext.endswith(".xlsx") else "odf"

                if search_active:
                    sheets_to_save = {
                        str(self.current_sheet or "Haetut"): export_df.copy()
                    }
                else:
                    sheets_to_save = {
                        str(name): sheet_df.copy()
                        for name, sheet_df in self.sheets.items()
                    }

                with pd.ExcelWriter(file_path, engine=engine) as writer:
                    used_names = set()
                    for sheet_index, (source_name, sheet_df) in enumerate(sheets_to_save.items()):
                        sheet_name = re.sub(
                            r'[\\/*?:\[\]]',
                            '_',
                            str(source_name or f"Taulukko {sheet_index + 1}")
                        ).strip()[:28] or f"Taulukko {sheet_index + 1}"

                        unique_name = sheet_name
                        suffix_number = 2
                        while unique_name.lower() in {name.lower() for name in used_names}:
                            suffix = f"_{suffix_number}"
                            unique_name = f"{sheet_name[:28-len(suffix)]}{suffix}"
                            suffix_number += 1
                        used_names.add(unique_name)

                        export_sheet_df = sheet_df
                        ods_formula_links = {}
                        if engine == "odf":
                            export_sheet_df = sheet_df.copy().astype(object)
                            if "Tiedosto" in export_sheet_df.columns:
                                for row_number, raw_value in export_sheet_df["Tiedosto"].items():
                                    source_path = Path(str(raw_value or "").strip())
                                    if source_path.exists():
                                        link_label = "Avaa EML-tiedosto"
                                        formula = self._calc_hyperlink_formula(
                                            [source_path],
                                            link_label,
                                        )
                                        export_sheet_df.at[row_number, "Tiedosto"] = formula
                                        ods_formula_links[formula] = [
                                            (source_path, link_label)
                                        ]
                            elif "Tiedosto" in export_sheet_df.index:
                                for record_name in export_sheet_df.columns:
                                    source_path = Path(
                                        str(export_sheet_df.at["Tiedosto", record_name] or "").strip()
                                    )
                                    if source_path.exists():
                                        link_label = "Avaa EML-tiedosto"
                                        formula = self._calc_hyperlink_formula(
                                            [source_path],
                                            link_label,
                                        )
                                        export_sheet_df.at["Tiedosto", record_name] = formula
                                        ods_formula_links[formula] = [
                                            (source_path, link_label)
                                        ]
                            if "Liitteet" in export_sheet_df.columns:
                                for row_number, raw_value in export_sheet_df["Liitteet"].items():
                                    paths = [
                                        Path(path.strip())
                                        for path in str(raw_value or "").split(";")
                                        if path.strip() and Path(path.strip()).exists()
                                    ]
                                    if not paths:
                                        continue
                                    formula = self._calc_hyperlink_formula(paths)
                                    export_sheet_df.at[row_number, "Liitteet"] = formula
                                    ods_formula_links[formula] = [
                                        (path, path.name)
                                        for path in paths
                                    ]
                            elif "Liitteet" in export_sheet_df.index:
                                for record_name in export_sheet_df.columns:
                                    raw_value = export_sheet_df.at["Liitteet", record_name]
                                    paths = [
                                        Path(path.strip())
                                        for path in str(raw_value or "").split(";")
                                        if path.strip() and Path(path.strip()).exists()
                                    ]
                                    if not paths:
                                        continue
                                    formula = self._calc_hyperlink_formula(paths)
                                    export_sheet_df.at["Liitteet", record_name] = formula
                                    ods_formula_links[formula] = [
                                        (path, path.name)
                                        for path in paths
                                    ]

                        sheet_df_for_write = (
                            export_sheet_df
                            if engine == "odf"
                            else sheet_df
                        )
                        sheet_df_for_write.to_excel(
                            writer,
                            sheet_name=unique_name,
                            index=False,
                            header=include_header
                        )

                        if engine == "odf":
                            from odf.namespaces import OFFICENS
                            from odf.table import TableCell, TableRow
                            from odf.text import A, P

                            for row in writer.sheets[unique_name].getElementsByType(TableRow):
                                for cell in row.getElementsByType(TableCell):
                                    formula = cell.attributes.get(
                                        (OFFICENS, "string-value"),
                                        "",
                                    )
                                    links = ods_formula_links.get(formula)
                                    if not links:
                                        continue

                                    cell.attributes.pop(
                                        (OFFICENS, "string-value"),
                                        None,
                                    )
                                    for child in list(cell.childNodes):
                                        cell.removeChild(child)
                                    for link_path, link_label in links:
                                        paragraph = P()
                                        hyperlink = A(
                                            href=link_path.resolve().as_uri(),
                                            type="simple",
                                        )
                                        hyperlink.addText(link_label)
                                        paragraph.addElement(hyperlink)
                                        cell.addElement(paragraph)

                        if source_name == "EML viestit" and engine == "openpyxl":
                            worksheet = writer.sheets[unique_name]
                            worksheet.freeze_panes = "A2" if include_header else None
                            worksheet.auto_filter.ref = worksheet.dimensions
                            try:
                                from openpyxl.styles import Alignment
                            except ImportError:
                                Alignment = None

                            for column_cells in worksheet.columns:
                                column_letter = column_cells[0].column_letter
                                header_value = str(column_cells[0].value or "")
                                if header_value == "Sisältö":
                                    width = 60
                                    if Alignment is not None:
                                        for cell in column_cells:
                                            cell.alignment = Alignment(
                                                vertical="top",
                                                wrap_text=True,
                                            )
                                elif header_value == "EML tietue":
                                    width = 28
                                elif header_value == "Tiedosto":
                                    width = 45
                                elif header_value == "Liitteet":
                                    width = 30
                                else:
                                    width = min(
                                        45,
                                        max(
                                            12,
                                            max(len(str(cell.value or "")) for cell in column_cells) + 2,
                                        ),
                                    )
                                worksheet.column_dimensions[column_letter].width = width

                            for column_cells in worksheet.columns:
                                header_value = str(column_cells[0].value or "")
                                if header_value not in ("Tiedosto", "Liitteet"):
                                    continue

                                for cell in column_cells[1:]:
                                    raw_value = str(cell.value or "").strip()
                                    if not raw_value:
                                        continue

                                    paths = [
                                        Path(path.strip())
                                        for path in raw_value.split(";")
                                        if path.strip() and Path(path.strip()).exists()
                                    ]
                                    if not paths:
                                        continue

                                    target = paths[0]
                                    if len(paths) > 1:
                                        if header_value == "Liitteet":
                                            cell.value = "\n".join(
                                                path.name for path in paths
                                            )
                                        else:
                                            cell.value = "Avaa liitekansio"
                                    elif header_value == "Tiedosto":
                                        cell.value = "Avaa EML-tiedosto"
                                    else:
                                        cell.value = paths[0].name

                                    cell.hyperlink = target.resolve().as_uri()
                                    cell.style = "Hyperlink"
            else:
                messagebox.showerror(
                    self.text["error"],
                    self.text["unknown_extension"],
                )
                return

            if ext.endswith((".xlsx", ".ods")):
                if search_active:
                    saved_sheet_count = 1
                    saved_row_count = len(export_df)
                else:
                    saved_sheet_count = len(sheets_to_save)
                    saved_row_count = sum(len(sheet_df) for sheet_df in sheets_to_save.values())
                messagebox.showinfo(
                    self.text["done"],
                    self.text["save_sheets_done"].format(
                        count=saved_sheet_count,
                        rows=saved_row_count,
                        path=file_path,
                    )
                )
            else:
                messagebox.showinfo(
                    self.text["done"],
                    self.text["save_rows_done"].format(
                        count=len(export_df),
                        path=file_path,
                    ),
                )

        except Exception as e:
            messagebox.showerror(
                self.text["error"],
                f"{self.text['save_failed_title']}:\n{e}",
            )

    def _save_as_vcard(self, file_path, version="3.0", df=None):
        is_ba2 = (version == "2.1")
        merged_contacts = {}
        group_members = {}
        output_blocks = []

        def format_adr_value(adr_text):
            # Palauttaa "katu | kau | kun | posti | maa" -> ";;katu;kau;kun;posti;maa"
            parts = [p.strip() for p in adr_text.split("|")]
            if len(parts) == 5:
                return f";;{';'.join(parts)}"
            return f";;{adr_text};;;;"

        source_sheets = [(self.current_sheet or "Yhteystiedot", df)] if df is not None else list(self.sheets.items())
        for sheet_name, sheet_df in source_sheets:
            if sheet_df is None or sheet_df.empty:
                continue

            for _, row in sheet_df.iterrows():
                full_name = str(row.get("Nimi", "")).strip()
                first = str(row.get("Etunimi", "")).strip()
                last = str(row.get("Sukunimi", "")).strip()
                nickname = str(row.get("Lempinimi", "")).strip()
                uid = str(row.get("UID", "")).strip()

                if not full_name and (first or last):
                    full_name = f"{first} {last}".strip()
                elif full_name and not (first or last):
                    parts = full_name.split(" ", 1)
                    first = parts[0]
                    last = parts[1] if len(parts) > 1 else ""

                phone = str(row.get("Puhelin", "")).strip()
                email_work = str(row.get("Sähköposti (työ)", "")).strip()
                email_home = str(row.get("Sähköposti (koti)", "")).strip()
                email_other = str(row.get("Sähköposti", "")).strip()
                org = str(row.get("Yritys", "")).strip()
                adr_home = str(row.get("Osoite (koti)", "")).strip()
                adr_work = str(row.get("Osoite (työ)", "")).strip()
                adr_other = str(row.get("Osoite", "")).strip()

                if not any([full_name, first, last, nickname, phone, email_work, email_home, email_other, org, adr_home, adr_work, adr_other]):
                    continue

                contact_key = uid if uid else (full_name.lower(), phone, email_work, email_home, email_other)

                if contact_key not in merged_contacts:
                    merged_contacts[contact_key] = {
                        "full_name": full_name, "first": first, "last": last,
                        "nickname": nickname, "uid": uid, "phone": phone,
                        "email_work": email_work, "email_home": email_home, "email_other": email_other,
                        "org": org, "adr_home": adr_home, "adr_work": adr_work, "adr_other": adr_other,
                        "categories": []
                    }

                if sheet_name not in ("Luokittelematon", "Yhteystiedot", "Taulukko 1"):
                    if sheet_name not in merged_contacts[contact_key]["categories"]:
                        merged_contacts[contact_key]["categories"].append(sheet_name)

        for idx, data in enumerate(merged_contacts.values()):
            lines = [
                "BEGIN:VCARD",
                f"VERSION:{version}",
                f"N:{data['last']};{data['first']};;;",
                f"FN:{data['full_name']}"
            ]

            if data["nickname"]:
                lines.append(f"NICKNAME:{data['nickname']}")

            if data["categories"]:
                if not is_ba2:
                    lines.append(f"CATEGORIES:{','.join(data['categories'])}")
                for grp in data["categories"]:
                    group_members.setdefault(grp, []).append(idx)

            if data["org"]:
                lines.append(f"ORG:{data['org']}")

            if data["phone"]:
                for p in [num.strip() for num in data["phone"].split(",") if num.strip()]:
                    if is_ba2:
                        lines.append(f"TEL;CELL:{p}")
                    elif version == "4.0":
                        lines.append(f"TEL;TYPE=cell:{p}")
                    else:
                        lines.append(f"TEL;TYPE=CELL:{p}")

            # Sähköpostit tyypeittäin
            for em in [m.strip() for m in data["email_work"].split(",") if m.strip()]:
                if is_ba2:
                    lines.append(f"EMAIL;INTERNET;WORK:{em}")
                elif version == "4.0":
                    lines.append(f"EMAIL;TYPE=work:{em}")
                else:
                    lines.append(f"EMAIL;TYPE=INTERNET,WORK:{em}")

            for em in [m.strip() for m in data["email_home"].split(",") if m.strip()]:
                if is_ba2:
                    lines.append(f"EMAIL;INTERNET;HOME:{em}")
                elif version == "4.0":
                    lines.append(f"EMAIL;TYPE=home:{em}")
                else:
                    lines.append(f"EMAIL;TYPE=INTERNET,HOME:{em}")

            for em in [m.strip() for m in data["email_other"].split(",") if m.strip()]:
                if is_ba2:
                    lines.append(f"EMAIL;INTERNET:{em}")
                elif version == "4.0":
                    lines.append(f"EMAIL:{em}")
                else:
                    lines.append(f"EMAIL;TYPE=INTERNET:{em}")

            # Osoitteet tyypeittäin
            for adr_field, type_lower, type_upper in [
                ("adr_home", "home", "HOME"),
                ("adr_work", "work", "WORK"),
                ("adr_other", "home", "HOME"),
            ]:
                if data[adr_field]:
                    for single_adr in [a.strip() for a in data[adr_field].split(";") if a.strip()]:
                        formatted = format_adr_value(single_adr)
                        if is_ba2:
                            lines.append(f"ADR;{type_upper}:{formatted}")
                        elif version == "4.0":
                            lines.append(f"ADR;TYPE={type_lower}:{formatted}")
                        else:
                            lines.append(f"ADR;TYPE={type_upper}:{formatted}")

            if data["uid"] and not is_ba2:
                lines.append(f"UID:{data['uid']}")

            lines.append("END:VCARD")
            output_blocks.append("\n".join(lines))

        if is_ba2 and group_members:
            grp_lines = ["BEGIN:GROUP"]
            for grp_name, members in group_members.items():
                grp_lines.append("BEGIN:GRP")
                grp_lines.append(f"GN:{grp_name}")
                for m_idx in members:
                    grp_lines.append(f"MEMBER:{m_idx}")
                grp_lines.append("END:GRP")
            grp_lines.append("END:GROUP")
            output_blocks.append("\n".join(grp_lines))

        with open(file_path, "w", encoding="utf-8", newline="\r\n") as f:
            f.write("\r\n".join(output_blocks) + "\r\n")


if __name__ == "__main__":

    root = tk.Tk()
    app = ODSViewerApp(root)
    if len(sys.argv) > 1:
        app.open_file(sys.argv[1]) 
    
    #if os.path.exists("data4.ods"):
    #    app.open_file("data4.ods")
    '''
    taulukko7=["Sarake A", "Sarake B", "Sarake C"]
    taulukko6=[[12, 23, 21], [55, 11, 89]]
    if not os.path.exists("data7.ods"):
        # Luodaan esimerkkidata, jos tiedostoa ei ole
        app.has_header_var.set(False)
        app.df = pd.DataFrame(taulukko6, columns=taulukko7)
        app.populate_tree(app.df)
        if  os.path.exists("data.ods"):
        app.open_file("data.ods")
        with open("te.txt","w") as fil:
            fil.write(str(app.df.shape))
    '''
    #root.title("Window With Icon")
    #root.geometry("300x200")
    # Load the image file from disk.
    icon = tk.PhotoImage(file="y:/dev/tes.png")
    # Set it as the window icon.
    root.iconphoto(True, icon)
    root.mainloop()