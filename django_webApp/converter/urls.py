from django.urls import path
from . import views

urlpatterns = [
    path('', views.indexConverter, name='index'),
    path('convert/', views.convert_file, name='convert_file'),
    path('api/formats/', views.get_supported_formats, name='supported_formats'),
    path('api/output-formats/', views.get_output_formats, name='output_formats'),
    path('test-pandoc/', views.test_pandoc, name='test_pandoc'),
]
