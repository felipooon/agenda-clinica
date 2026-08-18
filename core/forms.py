from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Cliente, Evento, Pago, Servicio, Perfil, Especialidad, Ficha, Centro

class FichaForm(forms.ModelForm):
    class Meta:
        model = Ficha
        fields = ['motivo_consulta', 'evaluacion', 'diagnostico', 'plan', 'rutina_asignada', 'mediciones', 'notas_generales', 'archivo_adjunto']

class DoctorRegistroForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=True, label="Nombre", widget=forms.TextInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500', 'placeholder': 'Ej. María'}))
    last_name = forms.CharField(max_length=30, required=True, label="Apellido", widget=forms.TextInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500', 'placeholder': 'Ej. González'}))
    email = forms.EmailField(required=True, label="Correo Electrónico", widget=forms.EmailInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500', 'placeholder': 'maria@ejemplo.com'}))
    telefono = forms.CharField(max_length=20, required=False, label="Teléfono de Contacto", widget=forms.TextInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500', 'placeholder': '+56 9 1234 5678'}))
    especialidad = forms.ModelChoiceField(queryset=Especialidad.objects.all(), required=False, label="Especialidad / Disciplina", empty_label="--- Seleccione Especialidad/Disciplina ---", widget=forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('first_name', 'last_name', 'email')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if not 'class' in field.widget.attrs:
                field.widget.attrs.update({'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'})

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        user.is_active = False
        if commit:
            user.save()
            perfil = user.perfil
            perfil.telefono = self.cleaned_data.get('telefono')
            perfil.especialidad = self.cleaned_data.get('especialidad')
            perfil.save()
        return user

class UserEditForm(forms.ModelForm):
    first_name = forms.CharField(max_length=30, required=True, label="Nombre", widget=forms.TextInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}))
    last_name = forms.CharField(max_length=30, required=True, label="Apellido", widget=forms.TextInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}))
    email = forms.EmailField(required=True, label="Correo Electrónico", widget=forms.EmailInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}))

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']

class PerfilEditForm(forms.ModelForm):
    telefono = forms.CharField(max_length=20, required=False, label="Teléfono de Contacto", widget=forms.TextInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}))
    especialidad = forms.ModelChoiceField(queryset=Especialidad.objects.all(), required=False, label="Especialidad / Disciplina", empty_label="--- Seleccione Especialidad/Disciplina ---", widget=forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}))

    class Meta:
        model = Perfil
        fields = ['telefono', 'especialidad']

class AdminPerfilEditForm(forms.ModelForm):
    telefono = forms.CharField(max_length=20, required=False, label="Teléfono de Contacto", widget=forms.TextInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}))
    especialidad = forms.ModelChoiceField(queryset=Especialidad.objects.all(), required=False, label="Especialidad / Disciplina", empty_label="--- Seleccione Especialidad/Disciplina ---", widget=forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}))
    rol = forms.ChoiceField(choices=Perfil.ROL_CHOICES, required=True, label="Rol en el Sistema", widget=forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}))
    centro = forms.ModelChoiceField(queryset=Centro.objects.all(), required=False, label="Centro Asociado (Opcional)", empty_label="--- Ninguno (Profesional Independiente) ---", widget=forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}))

    class Meta:
        model = Perfil
        fields = ['telefono', 'especialidad', 'rol', 'centro']

class ServicioForm(forms.ModelForm):
    class Meta:
        model = Servicio
        fields = ['nombre', 'precio_base']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500', 'placeholder': 'Ej. Sesión de Entrenamiento'}),
            'precio_base': forms.NumberInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500', 'placeholder': 'Ej. 35000'}),
        }

class ClienteForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super(ClienteForm, self).__init__(*args, **kwargs)

    class Meta:
        model = Cliente
        fields = ['rut', 'nombre', 'correo', 'telefono', 'fecha_nacimiento']
        widgets = {
            'rut': forms.TextInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500', 'placeholder': 'Ej. 12345678-9'}),
            'nombre': forms.TextInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500', 'placeholder': 'Ej. Juan Pérez'}),
            'correo': forms.EmailInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500', 'placeholder': 'ejemplo@correo.com'}),
            'telefono': forms.TextInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500', 'placeholder': '+56912345678'}),
            'fecha_nacimiento': forms.DateInput(attrs={'type': 'date', 'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}),
        }

    def clean_rut(self):
        rut = self.cleaned_data.get('rut')
        if rut:
            rut = rut.replace(".", "").replace("-", "").upper()
            cuerpo, dv = rut[:-1], rut[-1]
            formatted_rut = f"{cuerpo}-{dv}"
            
            if self.user:
                from .views import get_base_queryset
                from .models import Cliente
                base_qs = get_base_queryset(Cliente, self.user)
                if base_qs.filter(rut=formatted_rut).exists():
                    raise forms.ValidationError("Ya existe un cliente/paciente con este RUT en tu lista.")
            return formatted_rut
        return rut

    def clean_correo(self):
        correo = self.cleaned_data.get('correo')
        if correo and self.user:
            from .views import get_base_queryset
            from .models import Cliente
            base_qs = get_base_queryset(Cliente, self.user)
            if base_qs.filter(correo=correo).exists():
                raise forms.ValidationError("Ya existe un cliente/paciente con este correo en tu lista.")
        return correo

class EventoForm(forms.ModelForm):
    monto_pago = forms.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        required=True, 
        initial=0.00,
        label="Monto de la Cita ($)",
        widget=forms.NumberInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500', 'placeholder': 'Ej. 25000'})
    )
    metodo_pago = forms.ChoiceField(
        choices=Pago.METODO_OPCIONES, 
        required=True, 
        initial='Efectivo',
        label="Método de Pago",
        widget=forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'})
    )
    estado_pago = forms.ChoiceField(
        choices=Pago.ESTADO_OPCIONES, 
        required=True, 
        initial='Pendiente',
        label="Estado del Pago",
        widget=forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'})
    )

    class Meta:
        model = Evento
        fields = ['cliente', 'servicio', 'inicio', 'estado', 'usuario']
        widgets = {
            'cliente': forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}),
            'servicio': forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}),
            'inicio': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}),
            'estado': forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}),
            'usuario': forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super(EventoForm, self).__init__(*args, **kwargs)
        if self.user:
            perfil = getattr(self.user, 'perfil', None)
            if perfil and perfil.rol == 'Recepcionista' and perfil.centro:
                self.fields['cliente'].queryset = Cliente.objects.filter(usuario__perfil__centro=perfil.centro)
                self.fields['servicio'].queryset = Servicio.objects.filter(usuario__perfil__centro=perfil.centro)
                self.fields['usuario'].queryset = User.objects.filter(perfil__centro=perfil.centro, perfil__rol='Profesional')
                self.fields['usuario'].label = "Profesional / Entrenador"
                self.fields['usuario'].required = True
            else:
                self.fields['cliente'].queryset = Cliente.objects.filter(usuario=self.user)
                self.fields['servicio'].queryset = Servicio.objects.filter(usuario=self.user)
                if 'usuario' in self.fields:
                    self.fields['usuario'].widget = forms.HiddenInput()
                    self.fields['usuario'].required = False

    def clean(self):
        cleaned_data = super().clean()
        if self.user:
            perfil = getattr(self.user, 'perfil', None)
            if perfil and perfil.rol == 'Recepcionista':
                if cleaned_data.get('usuario'):
                    self.instance.usuario_id = cleaned_data.get('usuario').id
            else:
                self.instance.usuario_id = self.user.id
                cleaned_data['usuario'] = self.user
        return cleaned_data

class PagoForm(forms.ModelForm):
    class Meta:
        model = Pago
        fields = ['cliente', 'evento', 'monto', 'metodo_pago', 'estado']
        widgets = {
            'cliente': forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}),
            'evento': forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}),
            'monto': forms.NumberInput(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500', 'placeholder': 'Ej. 50000'}),
            'metodo_pago': forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}),
            'estado': forms.Select(attrs={'class': 'w-full bg-gray-50 border border-gray-200 rounded-xl p-3 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super(PagoForm, self).__init__(*args, **kwargs)
        if user:
            perfil = getattr(user, 'perfil', None)
            if perfil and perfil.rol == 'Recepcionista' and perfil.centro:
                self.fields['cliente'].queryset = Cliente.objects.filter(usuario__perfil__centro=perfil.centro)
                self.fields['evento'].queryset = Evento.objects.filter(usuario__perfil__centro=perfil.centro)
            else:
                self.fields['cliente'].queryset = Cliente.objects.filter(usuario=user)
                self.fields['evento'].queryset = Evento.objects.filter(usuario=user)
