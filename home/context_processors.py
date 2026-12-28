def cart_context(request):
    cart = request.session.get('cart', {})
    total_items = sum(cart.values())

    user_role = None
    is_admin = False
    is_thukho = False
    is_sale = False
    is_customer = False
    is_staff_role = False
    pending_orders_count = 0

    if request.user.is_authenticated:
        if request.user.is_superuser:
            user_role = 'ADMIN'
        elif hasattr(request.user, 'profile'):
            raw_role = request.user.profile.role
            user_role = 'CUSTOMER' if raw_role == 'USER' else raw_role
        else:
            user_role = 'CUSTOMER'

        is_admin = (user_role == 'ADMIN')
        is_thukho = (user_role == 'THUKHO')
        is_sale = (user_role == 'SALE')
        is_customer = (user_role == 'CUSTOMER')
        is_staff_role = is_admin or is_thukho or is_sale

        if is_admin or is_sale:
            try:
                from home.models import Order
                pending_orders_count = Order.objects.filter(status='PENDING').count()
            except Exception:
                pass

    return {
        'cart_total_items': total_items,
        'user_role': user_role,
        'is_admin': is_admin,
        'is_thukho': is_thukho,
        'is_sale': is_sale,
        'is_customer': is_customer,
        'is_staff_role': is_staff_role,
        'pending_orders_count': pending_orders_count,
    }
