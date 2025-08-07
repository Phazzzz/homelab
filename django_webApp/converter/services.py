import pypandoc
import os
import tempfile
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile

class PandocConverter:
    """Service de conversion de fichiers utilisant Pandoc"""
    
    # Formats supportés par Pandoc (seulement les formats réellement supportés)
    SUPPORTED_INPUT_FORMATS = {
        # Documents Microsoft Office (supportés)
        'docx': 'Microsoft Word',
        # 'doc': supprimé - pas supporté par Pandoc
        
        # OpenDocument (seulement les formats texte)
        'odt': 'OpenDocument Text',
        'fodt': 'Flat OpenDocument Text',
        # ods, odp, odg supprimés - pas des formats texte
        
        # Rich Text Format
        'rtf': 'Rich Text Format',
        
        # Plain Text
        'txt': 'Plain Text',
        
        # Markdown et variantes
        'md': 'Markdown',
        'mkd': 'Markdown',
        'mdwn': 'Markdown',
        'mdown': 'Markdown',
        'mdtext': 'Markdown',
        'markdown': 'Markdown',
        'Rmd': 'R Markdown',
        
        # HTML et XML
        'html': 'HTML',
        'htm': 'HTML',
        'xhtml': 'XHTML',
        
        # reStructuredText
        'rst': 'reStructuredText',
        'rest': 'reStructuredText',
        'restx': 'reStructuredText',
        
        # Wiki formats
        'textile': 'Textile',
        'mediawiki': 'MediaWiki',
        'wiki': 'MediaWiki',
        'mw': 'MediaWiki',
        'dokuwiki': 'DokuWiki',
        'doku': 'DokuWiki',
        'org': 'Emacs Org-mode',
        'opml': 'OPML',
        
        # LaTeX et académique
        'tex': 'LaTeX',
        'ltx': 'LaTeX',
        'latex': 'LaTeX',
        'context': 'ConTeXt',
        'texinfo': 'Texinfo',
        'texi': 'Texinfo',
        
        # Livres électroniques (seulement EPUB en entrée)
        'epub': 'EPUB',
        'epub2': 'EPUB 2',
        'epub3': 'EPUB 3',
        'fb2': 'FictionBook2',
        # mobi, azw, azw3 supprimés - pas supportés en entrée par Pandoc
        
        # Données
        'csv': 'CSV',
        'tsv': 'Tab-Separated Values',
        'json': 'Pandoc JSON',
        
        # Formats académiques
        'bib': 'BibTeX',
        'bibtex': 'BibTeX',
        'biblatex': 'BibLaTeX',
        'ris': 'RIS',
        'endnotexml': 'EndNote XML',
        'endnote': 'EndNote XML',
        'enl': 'EndNote',
        
        # Documentation
        'man': 'Manual Page',
        'groff': 'Groff',
        'roff': 'Roff',
        
        # Notebooks
        'ipynb': 'Jupyter Notebook',
        'notebook': 'Jupyter Notebook',
        
        # Autres formats Pandoc
        'native': 'Pandoc Native',
        'tcl': 'Pandoc Native',
        'icml': 'InDesign ICML',
        'tei': 'TEI Simple',
        'docbook': 'DocBook',
        'db': 'DocBook',
        'jats': 'JATS XML',
    }
    
    SUPPORTED_OUTPUT_FORMATS = {
        # Documents
        'pdf': 'PDF',
        'docx': 'Microsoft Word',
        'odt': 'OpenDocument Text',
        'rtf': 'Rich Text Format',
        'txt': 'Plain Text',
        'plain': 'Plain Text',
        
        # Web et HTML
        'html': 'HTML',
        'html5': 'HTML5',
        'xhtml': 'XHTML',
        
        # Markup
        'md': 'Markdown',
        'markdown': 'Markdown',
        'rst': 'reStructuredText',
        'textile': 'Textile',
        'mediawiki': 'MediaWiki',
        'dokuwiki': 'DokuWiki',
        'asciidoc': 'AsciiDoc',
        'asciidoctor': 'AsciiDoctor',
        'org': 'Emacs Org-mode',
        'opml': 'OPML',
        
        # LaTeX et typographie
        'tex': 'LaTeX',
        'latex': 'LaTeX',
        'beamer': 'Beamer (Présentations LaTeX)',
        'context': 'ConTeXt',
        'texinfo': 'Texinfo',
        'groff': 'Groff',
        'ms': 'Groff MS',
        'man': 'Manual Page',
        
        # Livres électroniques
        'epub': 'EPUB',
        'epub2': 'EPUB 2',
        'epub3': 'EPUB 3',
        'fb2': 'FictionBook2',
        
        # Présentations HTML
        'slidy': 'HTML Slidy',
        'slideous': 'Slideous',
        'dzslides': 'DZSlides',
        'revealjs': 'Reveal.js',
        's5': 'S5',
        'pptx': 'PowerPoint',
        
        # Formats académiques et documentation
        'jats': 'JATS XML',
        'tei': 'TEI Simple',
        'docbook': 'DocBook 4',
        'docbook4': 'DocBook 4',
        'docbook5': 'DocBook 5',
        'icml': 'InDesign ICML',
        'zimwiki': 'ZimWiki',
        'commonmark': 'CommonMark',
        'gfm': 'GitHub Flavored Markdown',
        'commonmark_x': 'CommonMark with Extensions',
        'markdown_mmd': 'MultiMarkdown',
        'markdown_phpextra': 'PHP Markdown Extra',
        'markdown_strict': 'Strict Markdown',
        
        # Formats de données
        'json': 'Pandoc JSON',
        'native': 'Pandoc Native',
        'csv': 'CSV',
        
        # Autres formats
        'xml': 'XML',
        'jira': 'Jira Wiki',
        'xwiki': 'XWiki',
        'haddock': 'Haddock',
        'creole': 'Creole',
        'muse': 'Muse',
        'typst': 'Typst',
        'csljson': 'CSL JSON',
        'bibtex': 'BibTeX',
        'biblatex': 'BibLaTeX',
    }
    
    # Matrice de compatibilité - seulement les formats réellement supportés par Pandoc
    CONVERSION_MATRIX = {
        # Documents Microsoft Office
        'docx': ['pdf', 'html', 'md', 'txt', 'plain', 'rtf', 'odt', 'tex', 'latex', 'epub', 'rst', 'asciidoc', 'docbook', 'jats'],
        
        # OpenDocument (seulement les formats texte)
        'odt': ['pdf', 'html', 'md', 'txt', 'plain', 'rtf', 'docx', 'tex', 'latex', 'epub', 'rst', 'asciidoc', 'docbook'],
        'fodt': ['pdf', 'html', 'md', 'txt', 'plain', 'rtf', 'docx', 'tex', 'latex', 'epub', 'rst'],
        
        # Rich Text Format
        'rtf': ['pdf', 'html', 'md', 'txt', 'plain', 'docx', 'odt', 'tex', 'latex', 'epub', 'rst', 'asciidoc'],
        
        # Texte simple
        'txt': ['pdf', 'html', 'md', 'docx', 'odt', 'rtf', 'tex', 'latex', 'epub', 'rst', 'asciidoc', 'docbook'],
        
        # Markdown et variantes (toutes normalisées vers 'markdown')
        'md': ['pdf', 'html', 'html5', 'docx', 'odt', 'rtf', 'txt', 'plain', 'tex', 'latex', 'beamer', 'epub', 'rst', 'asciidoc', 'slidy', 'revealjs', 'pptx', 'docbook', 'jats', 'tei', 'icml'],
        'mkd': ['pdf', 'html', 'html5', 'docx', 'odt', 'rtf', 'txt', 'plain', 'tex', 'latex', 'beamer', 'epub', 'rst', 'asciidoc', 'slidy', 'revealjs', 'pptx'],
        'mdwn': ['pdf', 'html', 'html5', 'docx', 'odt', 'rtf', 'txt', 'plain', 'tex', 'latex', 'beamer', 'epub', 'rst', 'asciidoc', 'slidy', 'revealjs', 'pptx'],
        'mdown': ['pdf', 'html', 'html5', 'docx', 'odt', 'rtf', 'txt', 'plain', 'tex', 'latex', 'beamer', 'epub', 'rst', 'asciidoc', 'slidy', 'revealjs', 'pptx'],
        'mdtext': ['pdf', 'html', 'html5', 'docx', 'odt', 'rtf', 'txt', 'plain', 'tex', 'latex', 'beamer', 'epub', 'rst', 'asciidoc', 'slidy', 'revealjs', 'pptx'],
        'markdown': ['pdf', 'html', 'html5', 'docx', 'odt', 'rtf', 'txt', 'plain', 'tex', 'latex', 'beamer', 'epub', 'rst', 'asciidoc', 'slidy', 'revealjs', 'pptx', 'docbook', 'jats', 'tei'],
        'Rmd': ['pdf', 'html', 'html5', 'docx', 'odt', 'rtf', 'txt', 'plain', 'tex', 'latex', 'beamer', 'epub', 'rst', 'asciidoc', 'slidy', 'revealjs', 'pptx'],
        
        # reStructuredText
        'rst': ['pdf', 'html', 'html5', 'docx', 'odt', 'rtf', 'txt', 'plain', 'tex', 'latex', 'md', 'epub', 'asciidoc', 'slidy', 'revealjs', 'docbook', 'man'],
        'rest': ['pdf', 'html', 'html5', 'docx', 'odt', 'rtf', 'txt', 'plain', 'tex', 'latex', 'md', 'epub', 'asciidoc', 'slidy', 'revealjs'],
        'restx': ['pdf', 'html', 'html5', 'docx', 'odt', 'rtf', 'txt', 'plain', 'tex', 'latex', 'md', 'epub', 'asciidoc', 'slidy', 'revealjs'],
        
        # Wiki formats
        'textile': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'tex', 'latex', 'rst', 'asciidoc'],
        'mediawiki': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'tex', 'latex', 'rst', 'asciidoc'],
        'wiki': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'tex', 'latex', 'rst', 'asciidoc'],
        'mw': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'tex', 'latex', 'rst', 'asciidoc'],
        'dokuwiki': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'tex', 'latex', 'rst', 'asciidoc'],
        'doku': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'tex', 'latex', 'rst', 'asciidoc'],
        'org': ['pdf', 'html', 'html5', 'docx', 'odt', 'md', 'txt', 'plain', 'tex', 'latex', 'beamer', 'rst', 'asciidoc', 'slidy', 'revealjs'],
        'opml': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'rst'],
        
        # HTML et XML (xhtml reste distinct)
        'html': ['pdf', 'docx', 'odt', 'md', 'txt', 'plain', 'rtf', 'tex', 'latex', 'epub', 'rst', 'asciidoc', 'docbook', 'xhtml'],
        'htm': ['pdf', 'docx', 'odt', 'md', 'txt', 'plain', 'rtf', 'tex', 'latex', 'epub', 'rst', 'asciidoc'],
        'xhtml': ['pdf', 'docx', 'odt', 'md', 'txt', 'plain', 'rtf', 'tex', 'latex', 'epub', 'rst', 'asciidoc', 'html'],
        
        # LaTeX et formats académiques
        'tex': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'rtf', 'rst', 'asciidoc', 'docbook'],
        'ltx': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'rtf', 'rst', 'asciidoc'],
        'latex': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'rtf', 'rst', 'asciidoc', 'docbook'],
        'context': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'rst'],
        'texinfo': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'rst', 'man'],
        'texi': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'rst', 'man'],
        
        # Livres électroniques (seulement EPUB supporté en entrée)
        'epub': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'rtf', 'tex', 'latex', 'rst', 'asciidoc'],
        'epub2': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'rtf', 'tex', 'latex', 'rst'],
        'epub3': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'rtf', 'tex', 'latex', 'rst'],
        'fb2': ['pdf', 'html', 'docx', 'odt', 'md', 'txt', 'plain', 'epub', 'rst', 'asciidoc'],
        
        # Données
        'csv': ['html', 'md', 'txt', 'plain', 'json'],
        'tsv': ['html', 'md', 'txt', 'plain', 'json', 'csv'],
        'json': ['html', 'md', 'txt', 'plain', 'csv', 'native'],
        
        # Formats académiques
        'bib': ['html', 'md', 'txt', 'plain', 'bibtex', 'biblatex', 'json'],
        'bibtex': ['html', 'md', 'txt', 'plain', 'biblatex', 'json'],
        'biblatex': ['html', 'md', 'txt', 'plain', 'bibtex', 'json'],
        'ris': ['html', 'md', 'txt', 'plain', 'bibtex', 'biblatex', 'json'],
        'endnotexml': ['html', 'md', 'txt', 'plain', 'bibtex', 'biblatex', 'json'],
        'endnote': ['html', 'md', 'txt', 'plain', 'bibtex', 'biblatex', 'json'],
        'enl': ['html', 'md', 'txt', 'plain', 'bibtex', 'biblatex', 'json'],
        
        # Documentation
        'man': ['html', 'md', 'txt', 'plain', 'pdf', 'groff'],
        'groff': ['html', 'md', 'txt', 'plain', 'pdf', 'man'],
        'roff': ['html', 'md', 'txt', 'plain', 'pdf', 'man'],
        
        # Notebooks
        'ipynb': ['html', 'md', 'txt', 'plain', 'pdf', 'tex', 'latex', 'rst', 'asciidoc'],
        'notebook': ['html', 'md', 'txt', 'plain', 'pdf', 'tex', 'latex', 'rst'],
        
        # Autres formats Pandoc
        'native': ['html', 'md', 'txt', 'plain', 'pdf', 'docx', 'odt', 'tex', 'latex', 'rst', 'asciidoc', 'json'],
        'tcl': ['html', 'md', 'txt', 'plain', 'pdf', 'docx', 'odt', 'tex', 'latex', 'rst', 'json'],
        'icml': ['html', 'md', 'txt', 'plain', 'pdf', 'docx', 'odt'],
        'tei': ['html', 'md', 'txt', 'plain', 'pdf', 'docx', 'odt', 'tex', 'latex', 'rst', 'asciidoc'],
        'docbook': ['html', 'md', 'txt', 'plain', 'pdf', 'docx', 'odt', 'tex', 'latex', 'rst', 'asciidoc', 'man'],
        'db': ['html', 'md', 'txt', 'plain', 'pdf', 'docx', 'odt', 'tex', 'latex', 'rst', 'asciidoc'],
        'jats': ['html', 'md', 'txt', 'plain', 'pdf', 'docx', 'odt', 'tex', 'latex', 'rst', 'asciidoc'],
    }
    
    @staticmethod
    def convert_file(input_file, input_format, output_format):
        """
        Convertit un fichier d'un format vers un autre
        
        Args:
            input_file: Fichier uploaded Django
            input_format: Format d'entrée (ex: 'docx')
            output_format: Format de sortie (ex: 'pdf')
            
        Returns:
            tuple: (success, result_file_content_or_error_message)
        """
        temp_input_path = None
        temp_output_path = None
        
        try:
            # Normaliser les formats pour Pandoc
            normalized_input_format = PandocConverter.normalize_format(input_format)
            normalized_output_format = PandocConverter.normalize_format(output_format)
            
            # Créer un fichier temporaire pour l'entrée
            with tempfile.NamedTemporaryFile(suffix=f'.{input_format}', delete=False) as temp_input:
                for chunk in input_file.chunks():
                    temp_input.write(chunk)
                temp_input_path = temp_input.name
            
            # Créer un chemin pour le fichier de sortie
            temp_output_path = tempfile.mktemp(suffix=f'.{output_format}')
            
            # Configuration des arguments extra pour certains formats
            extra_args = []
            if normalized_output_format == 'pdf':
                extra_args = [
                    '--pdf-engine=xelatex',
                    '--standalone'
                ]
            elif normalized_output_format in ['docx', 'odt']:
                extra_args = ['--standalone']
            
            # Effectuer la conversion avec pypandoc
            pypandoc.convert_file(
                temp_input_path,
                normalized_output_format,
                outputfile=temp_output_path,
                format=normalized_input_format,
                extra_args=extra_args
            )
            
            # Lire le fichier converti
            with open(temp_output_path, 'rb') as converted_file:
                converted_content = converted_file.read()
            
            return True, converted_content
            
        except Exception as e:
            return False, f"Erreur de conversion: {str(e)}"
            
        finally:
            # Nettoyer les fichiers temporaires
            if temp_input_path and os.path.exists(temp_input_path):
                try:
                    os.unlink(temp_input_path)
                except:
                    pass
            if temp_output_path and os.path.exists(temp_output_path):
                try:
                    os.unlink(temp_output_path)
                except:
                    pass
    
    @staticmethod
    def convert_text(input_text, input_format, output_format):
        """
        Convertit du texte d'un format vers un autre
        
        Args:
            input_text: Texte à convertir
            input_format: Format d'entrée (ex: 'markdown')
            output_format: Format de sortie (ex: 'html')
            
        Returns:
            tuple: (success, result_text_or_error_message)
        """
        try:
            # Normaliser les formats pour Pandoc
            normalized_input_format = PandocConverter.normalize_format(input_format)
            normalized_output_format = PandocConverter.normalize_format(output_format)
            
            # Configuration des arguments extra
            extra_args = []
            if normalized_output_format == 'pdf':
                extra_args = ['--pdf-engine=xelatex', '--standalone']
            elif normalized_output_format in ['docx', 'odt', 'html']:
                extra_args = ['--standalone']
            
            # Effectuer la conversion
            converted_text = pypandoc.convert_text(
                input_text,
                normalized_output_format,
                format=normalized_input_format,
                extra_args=extra_args
            )
            
            return True, converted_text
            
        except Exception as e:
            return False, f"Erreur de conversion: {str(e)}"
    
    @staticmethod
    def get_supported_conversions():
        """Retourne les conversions supportées"""
        return {
            'input': PandocConverter.SUPPORTED_INPUT_FORMATS,
            'output': PandocConverter.SUPPORTED_OUTPUT_FORMATS,
            'matrix': PandocConverter.CONVERSION_MATRIX
        }
    
    @staticmethod
    def normalize_format(format_str):
        """Normalise le format pour Pandoc - basé sur les formats réellement supportés"""
        # Dictionnaire de normalisation basé sur les formats Pandoc officiels
        format_mapping = {
            # Markdown et variantes (toutes vers 'markdown')
            'md': 'markdown',
            'mkd': 'markdown',
            'mdwn': 'markdown',
            'mdown': 'markdown',
            'mdtext': 'markdown',
            'Rmd': 'markdown',
            
            # HTML et variantes (htm vers html, mais xhtml reste xhtml)
            'htm': 'html',
            # xhtml reste 'xhtml' car c'est un format Pandoc distinct
            
            # LaTeX et variantes (tex et ltx vers latex)
            'tex': 'latex',
            'ltx': 'latex',
            
            # Plain text (txt vers plain, mais text reste problématique)
            'txt': 'plain',
            # 'text': évité car ambigu - peut être markdown ou plain
            
            # reStructuredText (rest et restx vers rst)
            'rest': 'rst',
            'restx': 'rst',
            
            # Microsoft Office (formats legacy - attention, support limité)
            # 'doc': 'docx',  # RETIRÉ - doc n'est PAS supporté par Pandoc
            # Les autres extensions Office restent telles quelles si supportées
            
            # OpenDocument (extensions vers format principal)
            'fodt': 'odt',  # Flat ODT vers ODT standard
            # ods, odp, odg ne sont PAS des formats texte - RETIRÉS
            
            # E-books - Kindle formats vers epub (support limité)
            # 'mobi': 'epub',  # RETIRÉ - mobi n'est pas un format d'entrée Pandoc
            # 'azw': 'epub',   # RETIRÉ - azw n'est pas supporté en entrée
            # 'azw3': 'epub',  # RETIRÉ - azw3 n'est pas supporté en entrée
            
            # EPUB versions
            'epub2': 'epub',  # EPUB 2 vers EPUB standard
            'epub3': 'epub',  # EPUB 3 vers EPUB standard en entrée
            
            # Wiki formats (aliases vers formats standards)
            'wiki': 'mediawiki',
            'mw': 'mediawiki',
            'doku': 'dokuwiki',
            
            # Documentation formats
            'groff': 'man',  # Groff vers man
            'roff': 'man',   # Roff vers man
            'texi': 'texinfo',  # .texi vers texinfo
            
            # Data formats
            'tsv': 'csv',  # TSV vers CSV (supporté par Pandoc)
            # psv n'est pas standard - RETIRÉ
            
            # Academic formats (extensions vers formats standards)
            'bib': 'bibtex',  # .bib vers bibtex
            'enl': 'endnotexml',  # EndNote vers endnotexml
            'endnote': 'endnotexml',
            
            # Code et documentation
            'notebook': 'ipynb',  # Alias vers ipynb
            'tcl': 'native',      # TCL vers native
            'db': 'docbook',      # .db vers docbook
            
            # Formats spéciaux Pandoc
            # Les autres formats restent tels quels s'ils sont standards Pandoc
        }
        
        # Normaliser la casse
        format_str = format_str.lower().strip()
        
        # Supprimer le point initial si présent
        if format_str.startswith('.'):
            format_str = format_str[1:]
        
        # Retourner le format normalisé ou le format original si pas de mapping
        return format_mapping.get(format_str, format_str)
    
    @staticmethod
    def get_output_formats_for_input(input_format):
        """Retourne les formats de sortie possibles pour un format d'entrée donné"""
        input_format = input_format.lower()
        
        if input_format in PandocConverter.CONVERSION_MATRIX:
            supported_outputs = PandocConverter.CONVERSION_MATRIX[input_format]
            return {
                format_key: PandocConverter.SUPPORTED_OUTPUT_FORMATS[format_key]
                for format_key in supported_outputs
                if format_key in PandocConverter.SUPPORTED_OUTPUT_FORMATS
            }
        
        # Si le format n'est pas dans la matrice, retourner les formats de base
        return {
            'pdf': 'PDF',
            'html': 'HTML',
            'txt': 'Plain Text'
        }
    
    @staticmethod
    def is_format_supported(file_format, conversion_type='input'):
        """Vérifie si un format est supporté"""
        formats = (PandocConverter.SUPPORTED_INPUT_FORMATS 
                  if conversion_type == 'input' 
                  else PandocConverter.SUPPORTED_OUTPUT_FORMATS)
        return file_format.lower() in formats
    