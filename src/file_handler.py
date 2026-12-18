"""
File handling operations for the JSON Translator.
"""
import json
import os
from typing import Any, Dict, Literal, Optional

from src.models.translation_data import TranslationResult
from src.utils.locale_resolution import LocaleMode, arb_locale, xml_qualifier
from src.utils.validation_utils import DuplicateKeyDetector


class FileHandler:
    """
    Handles file operations for the JSON Translator.
    """

    @staticmethod
    def _get_language_filename(
        language_code: str,
        file_type: Literal['json', 'arb', 'xml'],
        filename_pattern: Optional[str] = None,
        locale_mode: LocaleMode = LocaleMode.BASE
    ) -> str:
        """
        Generate the appropriate filename for a given language and file type.

        Args:
            language_code: Full language code (e.g., 'de-DE')
            file_type: The type of file ('json', 'arb', or 'xml')
            filename_pattern: The filename pattern for ARB files (e.g., 'app_{lang}.arb')
                            or the filename for XML files (e.g., 'strings.xml')

        Returns:
            The generated filename (or path segment for XML)

        Raises:
            ValueError: If file_type is 'arb' but filename_pattern is not provided
        """
        if file_type == 'arb':
            if not filename_pattern:
                raise ValueError("filename_pattern is required for ARB files")
            # ARB uses the base language ('de'); exact mode keeps Flutter's full name ('pt_BR')
            return filename_pattern.format(lang=arb_locale(language_code, locale_mode))
        elif file_type == 'json':
            return f"{language_code}.json"
        elif file_type == 'xml':
            # XML uses directory structure: values-{lang}/filename
            xml_filename = filename_pattern or 'strings.xml'
            return f"values-{xml_qualifier(language_code, locale_mode)}/{xml_filename}"
        else:
            raise ValueError(f"Unsupported file type: {file_type}")

    @staticmethod
    def load_json_file(file_path: str, validate_duplicates: bool = True) -> Dict[str, Any]:
        """
        Load and parse a JSON file with optional duplicate key validation.

        Args:
            file_path: Path to the JSON file
            validate_duplicates: If True, detect and reject duplicate keys (default: True)

        Returns:
            Parsed JSON content as a dictionary

        Raises:
            FileNotFoundError: If the file doesn't exist
            PermissionError: If the file can't be read due to permissions
            json.JSONDecodeError: If the file contains invalid JSON
            ValueError: If duplicate keys are detected (when validate_duplicates=True)
            IOError: For other I/O related errors
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Path not found at {file_path}")

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            if validate_duplicates:
                # Use enhanced duplicate detection with line numbers
                decoder = DuplicateKeyDetector(source=content)
                return decoder.decode(content)
            else:
                return json.loads(content)
        except PermissionError:
            raise PermissionError(f"Permission denied: Unable to read the file {file_path}")
        except json.JSONDecodeError as e:
            raise json.JSONDecodeError(
                f"Error parsing JSON file {file_path}: {str(e)}",
                e.doc,
                e.pos
            )
        except ValueError as e:
            # Duplicate key error from DuplicateKeyDetector
            raise ValueError(f"Validation error in {file_path}: {str(e)}")
        except IOError as e:
            raise IOError(f"Error reading file {file_path}: {str(e)}")

    @staticmethod
    def save_json_file(file_path: str, content: Dict[str, Any]) -> None:
        """
        Save content to a JSON file.

        Args:
            file_path: Path where the file should be saved
            content: Dictionary content to save as JSON

        Raises:
            IOError: If the file can't be written
        """
        try:
            # Ensure the directory exists
            os.makedirs(os.path.dirname(file_path), exist_ok=True)

            # Write a sibling first: an interrupted run never leaves a truncated translation.
            partial = f"{file_path}.{os.getpid()}.partial"
            try:
                with open(partial, "w", encoding="utf-8") as f:
                    json.dump(content, f, indent=2, ensure_ascii=False)
                os.replace(partial, file_path)
            finally:
                if os.path.exists(partial):
                    os.remove(partial)
        except IOError as e:
            raise IOError(f"Error saving file {file_path}: {str(e)}")

    @staticmethod
    def _load_json_by_language(
        base_path: str,
        language_code: str,
        file_type: Literal['json', 'arb', 'xml'],
        filename_pattern: Optional[str] = None,
        subdirectory: Optional[str] = None,
        label: str = "file",
        locale_mode: LocaleMode = LocaleMode.BASE,
    ) -> Dict[str, Any]:
        """
        Load a JSON/ARB/XML file for a specific language from the expected path.

        Args:
            base_path: Base path where the source file is located
            language_code: Language code to load for
            file_type: The type of the file ('json', 'arb', or 'xml')
            filename_pattern: The filename pattern for ARB files or XML files
            subdirectory: Optional subdirectory (e.g., '_overrides')
            label: Label for error messages (e.g., 'overrides', 'existing translations')

        Returns:
            Dictionary content, or empty dict if not found or on error
        """
        try:
            lang_filename = FileHandler._get_language_filename(
                language_code, file_type, filename_pattern, locale_mode
            )
        except ValueError as e:
            print(f"Warning: {str(e)}")
            return {}

        if file_type == 'xml':
            from src.utils.xml_handler import get_xml_output_path, load_android_xml
            if subdirectory:
                file_path = os.path.join(os.path.dirname(base_path), subdirectory, lang_filename)
            else:
                file_path = get_xml_output_path(base_path, language_code, locale_mode)
            if os.path.exists(file_path):
                try:
                    translations, _ = load_android_xml(file_path)
                    return translations
                except Exception as e:
                    print(f"Error loading XML {label} for {language_code}: {str(e)}")
                    return {}
            return {}

        # JSON/ARB
        path_parts = [os.path.dirname(base_path)]
        if subdirectory:
            path_parts.append(subdirectory)
        path_parts.append(lang_filename)
        file_path = os.path.join(*path_parts)

        if os.path.exists(file_path):
            try:
                return FileHandler.load_json_file(file_path)
            except (IOError, json.JSONDecodeError) as e:
                print(f"Error loading {label} for {language_code}: {str(e)}")
                return {}
        return {}

    @staticmethod
    def load_overrides(
        base_path: str,
        language_code: str,
        file_type: Literal['json', 'arb', 'xml'],
        filename_pattern: Optional[str] = None,
        locale_mode: LocaleMode = LocaleMode.BASE
    ) -> Dict[str, Any]:
        """Load override values for a specific language."""
        return FileHandler._load_json_by_language(
            base_path, language_code, file_type, filename_pattern,
            subdirectory="_overrides", label="overrides", locale_mode=locale_mode
        )

    @staticmethod
    def load_existing_translations(
        base_path: str,
        language_code: str,
        file_type: Literal['json', 'arb', 'xml'],
        filename_pattern: Optional[str] = None,
        locale_mode: LocaleMode = LocaleMode.BASE
    ) -> Dict[str, Any]:
        """Load existing translations for a specific language."""
        return FileHandler._load_json_by_language(
            base_path, language_code, file_type, filename_pattern,
            label="existing translations", locale_mode=locale_mode
        )

    @staticmethod
    def save_translation_result(
        result: TranslationResult,
        base_path: str,
        file_type: Literal['json', 'arb', 'xml'],
        filename_pattern: Optional[str] = None,
        xml_source_root: Any = None,
        use_cdata: bool = False,
        locale_mode: LocaleMode = LocaleMode.BASE
    ) -> None:
        """
        Save a translation result to a file, handling different file types.

        Args:
            result: The TranslationResult object to save
            base_path: Base path where the source file is located
            file_type: The type of the file ('json', 'arb', or 'xml')
            filename_pattern: The filename pattern for ARB files (e.g., 'app_{lang}.arb')
                            or the filename for XML files (e.g., 'strings.xml')
            xml_source_root: For XML files, the source XML root element (required for XML)
            use_cdata: For XML files, wrap strings in CDATA sections (default: False)
        """
        content_to_save = result.get_merged_content()

        if file_type == 'xml':
            # XML file handling
            if xml_source_root is None:
                print("Error: xml_source_root is required for XML file type")
                return

            from src.utils.xml_handler import build_translated_xml, get_xml_output_path, save_android_xml

            output_path = get_xml_output_path(base_path, result.language_code, locale_mode)

            try:
                # Build translated XML tree
                translated_root = build_translated_xml(xml_source_root, content_to_save)
                # Save to file
                save_android_xml(translated_root, output_path, use_cdata=use_cdata)
                print(f"Output file saved as {output_path}")
            except Exception as e:
                print(f"Error saving XML translation file for {result.language_code}:")
                print(f"Error details: {str(e)}")
            return

        # JSON/ARB file handling
        try:
            output_filename = FileHandler._get_language_filename(
                result.language_code, file_type, filename_pattern, locale_mode
            )
        except ValueError as e:
            print(f"Warning: {str(e)}")
            return

        output_path = os.path.join(
            os.path.dirname(base_path),
            output_filename
        )

        # Add @@locale for ARB files
        if file_type == 'arb':
            # @@locale: the simple language code ('de'), or Flutter's full name in exact mode
            locale_code = arb_locale(result.language_code, locale_mode)
            content_to_save = {"@@locale": locale_code, **content_to_save}
            # Ensure keys are sorted alphabetically, with @@locale first for ARB convention
            content_to_save = dict(sorted(content_to_save.items(), key=lambda item: (item[0] != '@@locale', item[0])))

        try:
            # Use the existing save_json_file method, as ARB is also JSON format
            FileHandler.save_json_file(output_path, content_to_save)
            print(f"Output file saved as {output_path}")
        except IOError as e:
            print(f"Error saving translation file for {result.language_code}:")
            print(f"Error details: {str(e)}")
