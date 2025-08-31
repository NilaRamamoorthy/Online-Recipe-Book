from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from .forms import RecipeForm, RecipeSearchForm, SignUpForm
from .models import Recipe, Category

# ---------- Auth: Signup (FBV) ----------
def signup(request):
    if request.user.is_authenticated:
        return redirect("recipes:recipe-list")
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, "Account created successfully. Welcome!")
            login(request, user)
            return redirect("recipes:recipe_list")
    else:
        form = SignUpForm()
    return render(request, "registration/signup.html", {"form": form})


# ---------- Recipe List (CBV) with manual search form + pagination ----------
class RecipeListView(ListView):
    model = Recipe
    template_name = "recipes/recipe_list.html"
    context_object_name = "recipes"
    paginate_by = 5

    def get_queryset(self):
        qs = Recipe.objects.select_related("author", "category").all()
        q = self.request.GET.get("q", "").strip()
        cat = self.request.GET.get("category", "").strip()
        if q:
            qs = qs.filter(
                Q(title__icontains=q) |
                Q(ingredients__icontains=q) |
                Q(steps__icontains=q)
            )
        if cat:
            qs = qs.filter(category__name__iexact=cat)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["search_form"] = RecipeSearchForm(self.request.GET or None)
        ctx["categories"] = Category.objects.all()
        return ctx


# ---------- Recipe Detail (CBV) ----------
class RecipeDetailView(DetailView):
    model = Recipe
    template_name = "recipes/recipe_detail.html"
    context_object_name = "recipe"


# ---------- Create (CBV) ----------
class RecipeCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Recipe
    form_class = RecipeForm
    template_name = "recipes/recipe_form.html"
    success_message = "Recipe '%(title)s' created successfully!"

    def form_valid(self, form):
        form.instance.author = self.request.user
        messages.success(self.request, "Your recipe has been submitted 🎉")
        return super().form_valid(form)


# ---------- Update (CBV) ----------
class AuthorRequiredMixin(UserPassesTestMixin):
    """Only allow the author to edit/delete."""
    def test_func(self):
        obj = self.get_object()
        return obj.author == self.request.user

class RecipeUpdateView(LoginRequiredMixin, AuthorRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Recipe
    form_class = RecipeForm
    template_name = "recipes/recipe_form.html"
    success_message = "Recipe '%(title)s' updated successfully!"


# ---------- Delete (CBV) ----------
class RecipeDeleteView(LoginRequiredMixin, AuthorRequiredMixin, DeleteView):
    model = Recipe
    template_name = "recipes/recipe_confirm_delete.html"
    success_url = reverse_lazy("recipes:recipe_list")

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, "Recipe deleted.")
        return super().delete(request, *args, **kwargs)
