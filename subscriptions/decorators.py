from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.core.exceptions import ImproperlyConfigured

def subscription_required(feature=None):
    """
    Decorator to require an active subscription.
    Optionally checks if the user's plan includes a specific feature.

    The feature can be either:
    - a string that must appear in the plan's 'features' JSON list, or
    - a model field name (e.g., 'mentorship_hours') that must have a value > 0.

    Usage:
        @subscription_required()                     # any active subscription
        @subscription_required(feature='mentorship') # plan includes 'mentorship' in features OR mentorship_hours > 0
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            # 1. User must be authenticated
            if not request.user.is_authenticated:
                return redirect('login')

            # 2. Check subscription exists and is active
            sub = getattr(request.user, 'subscription', None)
            if not sub or not sub.is_active():
                messages.warning(
                    request,
                    "You need an active subscription to access this feature."
                )
                return redirect('subscription_plans')  # adjust URL name as needed

            # 3. Optional feature check
            if feature:
                plan = sub.plan
                if plan is None:
                    messages.warning(request, "Your subscription has no plan assigned.")
                    return redirect('subscription_plans')

                # Try to interpret feature as a model field with numeric limit
                if hasattr(plan, feature):
                    value = getattr(plan, feature)
                    # Assume fields like mentorship_hours, max_signals, etc. should be > 0
                    if isinstance(value, (int, float)) and value <= 0:
                        messages.warning(
                            request,
                            f"Your plan does not include '{feature}'. Please upgrade."
                        )
                        return redirect('subscription_plans')
                # Otherwise, treat feature as a string to look for in the JSON features list
                elif feature not in plan.features:
                    messages.warning(
                        request,
                        f"Your plan does not include '{feature}'. Please upgrade."
                    )
                    return redirect('subscription_plans')

            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator