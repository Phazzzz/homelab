from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from .forms import FileConversionForm
from .services import PandocConverter
import json
import mimetypes
import traceback
import os
import tempfile


def indexConverter(request):
    """Vue principale de l'interface de conversion"""
    form = FileConversionForm()
    supported_formats = PandocConverter.get_supported_conversions()
    
    context = {
        'form': form,
        'supported_formats': supported_formats,
    }
    return render(request, 'converter/index.html', context)


def convert_file(request):
    """Vue pour gérer la conversion de fichiers"""
    if request.method == 'POST':
        temp_file_path = None
        try:
            # Debug: voir ce qui est reçu
            print(f"Files reçus: {request.FILES}")
            print(f"POST data: {request.POST}")
            
            form = FileConversionForm(request.POST, request.FILES)
            
            if form.is_valid():
                uploaded_file = form.cleaned_data['file']
                output_format = form.cleaned_data['output_format']
                
                print(f"Fichier: {uploaded_file.name}, Format sortie: {output_format}")
                
                # Créer un fichier temporaire pour éviter le stockage Django automatique
                suffix = f".{uploaded_file.name.split('.')[-1].lower()}"
                temp_fd, temp_file_path = tempfile.mkstemp(suffix=suffix)
                
                try:
                    # Écrire le contenu du fichier uploadé dans le fichier temporaire
                    with os.fdopen(temp_fd, 'wb') as temp_file:
                        for chunk in uploaded_file.chunks():
                            temp_file.write(chunk)
                    
                    # Créer un objet de type fichier pour le converter
                    class TempFile:
                        def __init__(self, path, name):
                            self.temporary_file_path = path
                            self.name = name
                        
                        def read(self):
                            with open(self.temporary_file_path, 'rb') as f:
                                return f.read()
                        
                        def chunks(self, chunk_size=8192):
                            with open(self.temporary_file_path, 'rb') as f:
                                while True:
                                    chunk = f.read(chunk_size)
                                    if not chunk:
                                        break
                                    yield chunk
                    
                    temp_file_obj = TempFile(temp_file_path, uploaded_file.name)
                    
                    # Détecter le format d'entrée
                    input_format = uploaded_file.name.split('.')[-1].lower()
                    
                    # Effectuer la conversion
                    success, result = PandocConverter.convert_file(
                        temp_file_obj, input_format, output_format
                    )
                    
                    if success:
                        # Préparer la réponse de téléchargement
                        response = HttpResponse(
                            result, 
                            content_type=mimetypes.guess_type(f'file.{output_format}')[0] or 'application/octet-stream'
                        )
                        
                        # Générer le nom de fichier de sortie
                        original_name = uploaded_file.name.rsplit('.', 1)[0]
                        output_filename = f"{original_name}.{output_format}"
                        
                        response['Content-Disposition'] = f'attachment; filename="{output_filename}"'
                        return response
                    else:
                        # Erreur de conversion
                        print(f"Erreur de conversion: {result}")
                        return JsonResponse({
                            'success': False,
                            'error': result
                        }, status=400)
                        
                except Exception as e:
                    # En cas d'erreur dans le traitement du fichier temporaire
                    print(f"Erreur dans le traitement du fichier temporaire: {e}")
                    raise e
                    
            else:
                # Erreurs de formulaire
                print(f"Erreurs de formulaire: {form.errors}")
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                }, status=400)
                
        except Exception as e:
            print(f"Exception dans convert_file: {e}")
            print(f"Traceback: {traceback.format_exc()}")
            return JsonResponse({
                'success': False,
                'error': f"Erreur serveur: {str(e)}"
            }, status=500)
        finally:
            # Nettoyage garanti du fichier temporaire
            if temp_file_path and os.path.exists(temp_file_path):
                try:
                    os.unlink(temp_file_path)
                    print(f"Fichier temporaire supprimé: {temp_file_path}")
                except OSError as e:
                    print(f"Erreur lors de la suppression du fichier temporaire {temp_file_path}: {e}")
    
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée'}, status=405)


def get_supported_formats(request):
    """API pour obtenir les formats supportés"""
    formats = PandocConverter.get_supported_conversions()
    return JsonResponse(formats)


def get_output_formats(request):
    """API pour obtenir les formats de sortie selon le format d'entrée"""
    input_format = request.GET.get('input_format', '').lower()
    
    if not input_format:
        return JsonResponse({'error': 'Format d\'entrée requis'}, status=400)
    
    if not PandocConverter.is_format_supported(input_format, 'input'):
        return JsonResponse({'error': 'Format d\'entrée non supporté'}, status=400)
    
    output_formats = PandocConverter.get_output_formats_for_input(input_format)
    return JsonResponse({
        'input_format': input_format,
        'output_formats': output_formats
    })


def test_pandoc(request):
    """Vue de test pour vérifier que Pandoc fonctionne"""
    success, message = PandocConverter.test_pandoc()
    return JsonResponse({
        'success': success,
        'message': message
    })

