from django import forms
from .services import PandocConverter

class FileConversionForm(forms.Form):
    """Formulaire pour la conversion de fichiers"""
    
    file = forms.FileField(
        label="Choisir un fichier",
        help_text="Formats supportés: " + ", ".join(PandocConverter.SUPPORTED_INPUT_FORMATS.keys()),
        widget=forms.ClearableFileInput(attrs={
            'class': 'block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-red-50 file:text-red-700 hover:file:bg-red-100',
            'accept': '.' + ','.join(['.' + fmt for fmt in PandocConverter.SUPPORTED_INPUT_FORMATS.keys()])
        }),
        required=True
    )
    
    output_format = forms.ChoiceField(
        label="Format de sortie",
        choices=[(k, v) for k, v in PandocConverter.SUPPORTED_OUTPUT_FORMATS.items()],
        widget=forms.Select(attrs={
            'class': 'block w-full mt-1 border-gray-300 rounded-md shadow-sm focus:border-red-500 focus:ring-red-500'
        }),
        required=True
    )
    
    def clean_file(self):
        file = self.cleaned_data.get('file')
        if not file:
            raise forms.ValidationError("Aucun fichier sélectionné.")
            
        # Extraire l'extension du fichier
        if '.' not in file.name:
            raise forms.ValidationError("Le fichier doit avoir une extension.")
            
        file_extension = file.name.split('.')[-1].lower()
        
        # Vérifier si le format est supporté
        if not PandocConverter.is_format_supported(file_extension, 'input'):
            raise forms.ValidationError(
                f"Format {file_extension} non supporté. "
                f"Formats acceptés: {', '.join(PandocConverter.SUPPORTED_INPUT_FORMATS.keys())}"
            )
        
        # Vérifier la taille du fichier (max 50MB)
        if file.size > 50 * 1024 * 1024:  # 50MB
            raise forms.ValidationError("Le fichier est trop volumineux (max 50MB).")
        
        return file
    
    def clean_output_format(self):
        output_format = self.cleaned_data.get('output_format')
        if not output_format:
            raise forms.ValidationError("Veuillez sélectionner un format de sortie.")
        
        if not PandocConverter.is_format_supported(output_format, 'output'):
            raise forms.ValidationError("Format de sortie non supporté.")
            
        return output_format
