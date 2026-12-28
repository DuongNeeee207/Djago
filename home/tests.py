from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User

from .models import Category, Product, Order, StockIssue, UserProfile


class RolePermissionsAndWorkflowTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser('admin_test', 'admin@test.com', 'pass123456')

        self.thukho_user = User.objects.create_user('thukho_test', password='pass123456')
        self.thukho_user.profile.role = 'THUKHO'
        self.thukho_user.profile.save()

        self.sale_user = User.objects.create_user('sale_test', password='pass123456')
        self.sale_user.profile.role = 'SALE'
        self.sale_user.profile.save()

        self.customer_user = User.objects.create_user('cust_test', password='pass123456')
        self.customer_user.profile.role = 'CUSTOMER'
        self.customer_user.profile.save()

        self.category = Category.objects.create(name='Rau lá')
        self.product = Product.objects.create(
            sku='RAU001',
            name='Rau muống sạch',
            category=self.category,
            cost_price=Decimal('10000'),
            retail_price=Decimal('18000'),
            stock_quantity=50,
        )

    def test_thukho_permissions_and_workflows(self):
        self.client.force_login(self.thukho_user)

        # Allowed: category creation
        resp = self.client.post(reverse('admin_category_list'), {'action': 'create', 'name': 'Trái cây'})
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(Category.objects.filter(name='Trái cây').exists())

        # Allowed: stock issue creation (xuất kho)
        resp = self.client.post(reverse('admin_issue_create'), {
            'issue_type': 'SALE',
            'receiver_name': 'Quầy A',
            'product_ids[]': [str(self.product.id)],
            'quantities[]': ['5'],
            'export_prices[]': ['18000'],
        })
        self.assertEqual(resp.status_code, 302)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 45)
        self.assertEqual(StockIssue.objects.count(), 1)

        # Forbidden: orders and user management
        resp_orders = self.client.get(reverse('admin_order_list'))
        self.assertRedirects(resp_orders, reverse('admin_dashboard'))
        resp_users = self.client.get(reverse('admin_user_management'))
        self.assertRedirects(resp_users, reverse('admin_dashboard'))

    def test_sale_permissions_and_workflows(self):
        self.client.force_login(self.sale_user)

        # Allowed: create order
        resp = self.client.post(reverse('admin_order_create'), {
            'customer_name': 'Anh Nam',
            'customer_phone': '0901234567',
            'shipping_address': 'Quận 1',
            'payment_method': 'CASH',
            'product_ids[]': [str(self.product.id)],
            'quantities[]': ['3'],
        })
        self.assertEqual(resp.status_code, 302)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 47)

        order = Order.objects.first()
        self.assertIsNotNone(order)
        self.assertEqual(order.payment_status, 'UNPAID')

        # Allowed: pay order
        resp_pay = self.client.post(reverse('admin_order_pay', args=[order.pk]))
        self.assertEqual(resp_pay.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, 'PAID')

        # Allowed: change order status
        resp_status = self.client.post(reverse('admin_order_detail', args=[order.pk]), {
            'action': 'update_status',
            'status': 'COMPLETED',
        })
        self.assertEqual(resp_status.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.status, 'COMPLETED')

        # Forbidden: warehouse & user management
        resp_cat = self.client.get(reverse('admin_category_list'))
        self.assertRedirects(resp_cat, reverse('admin_dashboard'))
        resp_issue = self.client.get(reverse('admin_issue_list'))
        self.assertRedirects(resp_issue, reverse('admin_dashboard'))
        resp_users = self.client.get(reverse('admin_user_management'))
        self.assertRedirects(resp_users, reverse('admin_dashboard'))

    def test_customer_permissions_and_checkout_payment(self):
        self.client.force_login(self.customer_user)

        # Forbidden: manage dashboard
        resp_admin = self.client.get(reverse('admin_dashboard'))
        self.assertRedirects(resp_admin, reverse('home'))

        # Allowed: add to cart & checkout & pay
        self.client.post(reverse('cart_add', args=[self.product.id]), {'quantity': 2})
        resp_checkout = self.client.post(reverse('checkout'), {
            'customer_name': 'Chị Lan',
            'customer_phone': '0987654321',
            'shipping_address': 'Quận 3',
            'payment_method': 'TRANSFER',
        })
        self.assertEqual(resp_checkout.status_code, 302)
        order = Order.objects.get(customer_user=self.customer_user)
        self.assertEqual(order.payment_method, 'TRANSFER')
        self.assertEqual(order.payment_status, 'UNPAID')

        resp_pay = self.client.post(reverse('customer_pay_order', args=[order.pk]), {
            'payment_method': 'TRANSFER',
        })
        self.assertEqual(resp_pay.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, 'PAID')

    def test_admin_can_assign_all_four_roles(self):
        self.client.force_login(self.admin_user)
        for role_code in ('THUKHO', 'SALE', 'CUSTOMER', 'ADMIN'):
            resp = self.client.post(reverse('admin_user_management'), {
                'user_id': self.customer_user.id,
                'role': role_code,
            })
            self.assertEqual(resp.status_code, 302)
            self.customer_user.profile.refresh_from_db()
            self.assertEqual(self.customer_user.profile.role, role_code)
