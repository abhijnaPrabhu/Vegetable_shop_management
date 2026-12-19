from nicegui import ui,app
import os
import hmac
from datetime import date, timedelta, datetime
from dotenv import load_dotenv

from email_service import send_email
from nicegui import run
from email.utils import parseaddr

load_dotenv()

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

app.add_static_files('/static', str(BASE_DIR / 'static'))

ui.add_head_html(
    '<link rel="stylesheet" href="/static/style.css">',
    shared=True
)


def apply_theme():

    ui.add_head_html(
        '<link rel="stylesheet" href="/static/style.css">'
    )

    ui.colors(
        primary='#166534',
        positive='#16a34a',
        secondary='#22c55e'
    )

def require_customer():

    name = app.storage.user.get('customer_name')
    place = app.storage.user.get('customer_place')

    if not name or not place:
        ui.navigate.to('/')
        return False

    return True


def is_admin_logged_in():

    if not app.storage.user.get('is_admin', False):
        return False

    username = app.storage.user.get('admin_username')
    stored_version = app.storage.user.get('session_version')

    if not username or stored_version is None:
        return False

    current_version = get_session_version(username)



    if current_version is None or stored_version != current_version:

        app.storage.user.pop('is_admin', None)
        app.storage.user.pop('admin_username', None)
        app.storage.user.pop('session_version', None)

        return False

    return True



def require_admin():
    if not is_admin_logged_in():
        ui.navigate.to('/admin/login')
        return False
    return True

def admin_logout():
    app.storage.user.pop('is_admin',None)
    app.storage.user.pop('admin_username',None)
    app.storage.user.pop('session_version',None)

    ui.notify(
        'Logged out sucessfully',type='positive'
    )

    ui.navigate.to('/admin/login')


@ui.page('/admin/login')
def admin_login():

    apply_theme()

    if not admin_exists():
        ui.navigate.to('/admin/setup')
        return

    if is_admin_logged_in():
        ui.navigate.to('/admin')
        return

    with ui.card().classes('auth-card gap-4 absolute-center'):

        # BRAND AND HEADING
        with ui.column().classes('w-full items-center gap-2'):

            ui.icon('eco').classes(
                'text-5xl text-green-800'
            )

            ui.label('VeggieMart').classes('brand-title')

            ui.label('Admin Login').classes('auth-title')

            ui.label(
                'Sign in to manage your shop.'
            ).classes('subtitle text-center')

        # INPUT FIELDS
        username = ui.input(
            'Username'
        ).props('outlined rounded').classes('w-full')

        password = ui.input(
            'Password',
            password=True,
            password_toggle_button=True
        ).props('outlined rounded').classes('w-full')

        # LOGIN FUNCTION
        def login():

            entered_username = (username.value or '').strip()
            entered_password = password.value or ''

            try:
                session_version = authenticate_admin(
                    entered_username,
                    entered_password
                )

            except ValueError:
                ui.notify(
                    'Unable to log in. Please try again later.',
                    type='negative'
                )
                return

            if session_version is not None:

                app.storage.user['is_admin'] = True
                app.storage.user['admin_username'] = entered_username
                app.storage.user['session_version'] = session_version

                ui.notify(
                    'Login successful!',
                    type='positive'
                )

                ui.navigate.to('/admin')

            else:
                ui.notify(
                    'Invalid username or password',
                    type='negative'
                )

        # LOGIN BUTTON
        ui.button(
            'Login',
            on_click=login,
            icon='login'
        ).classes('primary-button w-full')

        ui.link(
            'Forgot Password?',
            '/admin/forgot-password'
        ).classes('self-center text-green-700')

        ui.separator()

        ui.link(
            'Back to Home',
            '/'
        ).classes('self-center text-gray-500')
    
from database import (
    add_vegetable,
    get_vegetables,
    update_vegetable,
    set_vegetable_active,
    set_daily_stock,
    get_today_stock,
    get_available_vegetables_today,
    place_order,
    get_orders,
    get_order_items,
    update_order_status,
    get_order_history,
    get_filtered_order_history,
    get_sales_summary,
    create_admin_user,
    admin_exists,
    verify_admin_login,
    change_admin_password,
    get_admin_details,
    create_otp,
    verify_and_save_email,
    request_password_reset,
    reset_admin_password,
    authenticate_admin,
    get_session_version
)

@ui.page('/admin/forgot-password')
def forgot_password_page():

    apply_theme()

    if is_admin_logged_in():
        ui.navigate.to('/admin')
        return

    with ui.card().classes('auth-card gap-4'):

        ui.label('Forgot Password').classes(
            'text-2xl font-bold text-green-700'
        )

        ui.label(
            'Recover access to your VeggieMart account'
        ).classes('text-gray-500')

        username = ui.input(
            'Username'
        ).classes('w-full')

        async def send_reset_otp():

            entered_username = (username.value or '').strip()

            if not entered_username:
                ui.notify(
                    'Enter your username',
                    type='negative'
                )
                return

            send_button.disable()

            try:
                result = await run.io_bound(
                    request_password_reset,
                    entered_username
                )

                if result is not None:

                    email, otp = result

                    await run.io_bound(
                        send_email,
                        email,
                        'VeggieMart Password Reset',
                        f'Your password reset OTP is {otp}. '
                        'It expires in 5 minutes. '
                        'Do not share this code with anyone.'
                    )

            except Exception:
                pass

            finally:
                send_button.enable()

            ui.notify(
                'If your account has a registered recovery email, '
                'an OTP will be sent when eligible.',
                type='info'
            )

        send_button = ui.button(
            'Send OTP',
            on_click=send_reset_otp
        ).classes('w-full')

        ui.separator()

        otp_input = ui.input(
            'Enter 6-digit OTP'
        ).classes('w-full')

        new_password = ui.input(
            'New Password',
            password=True,
            password_toggle_button=True
        ).classes('w-full')

        confirm_password = ui.input(
            'Confirm New Password',
            password=True,
            password_toggle_button=True
        ).classes('w-full')

        async def reset_password():

            entered_username = (username.value or '').strip()
            otp = (otp_input.value or '').strip()
            password = new_password.value or ''

            if not entered_username:
                ui.notify(
                    'Enter your username',
                    type='negative'
                )
                return

            if len(otp) != 6 or not otp.isascii() or not otp.isdigit():
                ui.notify(
                    'Enter a valid 6-digit OTP',
                    type='negative'
                )
                return

            if password != confirm_password.value:
                ui.notify(
                    'Passwords do not match',
                    type='negative'
                )
                return

            if len(password) < 12:
                ui.notify(
                    'Password must contain at least 12 characters',
                    type='negative'
                )
                return

            reset_button.disable()

            try:
                await run.io_bound(
                    reset_admin_password,
                    entered_username,
                    otp,
                    password
                )

            except Exception:
                ui.notify(
                    'Password reset failed. '
                    'Check your OTP or request a new one.',
                    type='negative'
                )
                return

            finally:
                reset_button.enable()

            app.storage.user.pop('is_admin', None)
            app.storage.user.pop('admin_username', None)
            app.storage.user.pop('session_version',None)

            ui.notify(
                'Password reset successfully! Please log in.',
                type='positive'
            )

            ui.navigate.to('/admin/login')

        reset_button = ui.button(
            'Reset Password',
            on_click=reset_password
        ).classes('w-full')

        ui.button(
            'Back to Login',
            on_click=lambda: ui.navigate.to('/admin/login')
        ).props('outline').classes('w-full')


@ui.page('/admin/recovery-email')
def recovery_email_page():

    apply_theme()

    if not require_admin():
        return

    username = app.storage.user.get('admin_username')

    if not username:
        admin_logout()
        return

    admin = get_admin_details(username)

    if admin is None:
        admin_logout()
        return

    admin_id, _, registered_email = admin

    with ui.card().classes('auth-card gap-4'):

        ui.label('Recovery Email').classes(
            'text-2xl font-bold text-green-700'
        )

        ui.label(
            'Register an email to recover your account'
        ).classes('text-gray-500')

        ui.label(
            f'Registered email: {registered_email or "Not registered"}'
        )

        email_input = ui.input(
            'Recovery Email'
        ).classes('w-full')

        password_input = ui.input(
            'Current Password',
            password=True,
            password_toggle_button=True
        ).classes('w-full')

        otp_input = ui.input(
            'Enter 6-digit OTP'
        ).classes('w-full')

        async def request_otp():

            if not require_admin():
                return

            email = (email_input.value or '').strip().lower()
            password = password_input.value or ''

            if (
                parseaddr(email)[1] != email
                or email.count('@') != 1
                or not all(email.split('@'))
                or any(c.isspace() for c in email)
            ):
                ui.notify(
                    'Enter a valid email address',
                    type='negative'
                )
                return

            if not verify_admin_login(username, password):
                ui.notify(
                    'Current password is incorrect',
                    type='negative'
                )
                return

            send_button.disable()

            try:
                otp = create_otp(
                    admin_id,
                    email,
                    'verify_email'
                )

                await run.io_bound(
                    send_email,
                    email,
                    'VeggieMart Email Verification',
                    f'Your verification OTP is {otp}. '
                    'It expires in 5 minutes.'
                )

                ui.notify(
                    'OTP sent successfully',
                    type='positive'
                )

            except ValueError as error:
                ui.notify(str(error), type='negative')

            except Exception:
                ui.notify(
                    'Unable to send OTP. Please try again later.',
                    type='negative'
                )

            finally:
                send_button.enable()

        def save_email():

            if not require_admin():
                return

            email = (email_input.value or '').strip().lower()
            password = password_input.value or ''
            otp = (otp_input.value or '').strip()

            if len(otp) != 6 or not otp.isascii() or not otp.isdigit():
                ui.notify(
                    'Enter a valid 6-digit OTP',
                    type='negative'
                )
                return

            try:
                verify_and_save_email(
                    username,
                    password,
                    email,
                    otp
                )

                ui.notify(
                    'Recovery email verified successfully!',
                    type='positive'
                )

                ui.navigate.to('/admin')

            except ValueError as error:
                ui.notify(str(error), type='negative')

            except Exception:
                ui.notify(
                    'Unable to verify recovery email',
                    type='negative'
                )

        send_button = ui.button(
            'Send OTP',
            on_click=request_otp
        ).classes('w-full')

        ui.button(
            'Verify and Save Email',
            on_click=save_email
        ).classes('w-full')

        ui.button(
            'Back to Dashboard',
            on_click=lambda: ui.navigate.to('/admin')
        ).props('outline').classes('w-full')

@ui.page('/admin/change-password')
def change_password_page():

    apply_theme()

    if not require_admin():
        return

    with ui.card().classes('auth-card gap-4'):
        ui.label('Change password').classes('text-2xl font-bold text-green-700')

        current_password=ui.input('Current password',password=True,password_toggle_button=True).classes('w-full')

        new_password=ui.input(
            'New password',
            password=True,
            password_toggle_button=True
        ).classes('w-full')

        confirm_password=ui.input(
            'Confirm new password',
            password=True,
            password_toggle_button=True
        ).classes('w-full')

        def save_password():
            if not require_admin():
                return

            if new_password.value!=confirm_password.value:
                ui.notify(
                    'Passwords do not match',
                    type='negative'
                )
                return
            username=app.storage.user.get('admin_username')

            if not username:
                admin_logout()
                return
            try:
                change_admin_password(
                    username,
                    current_password.value or '',
                    new_password.value or ''
                )
            except ValueError as error:
                ui.notify(str(error),type='negative')
                return

            except Exception:
                ui.notify(
                    'Unable to change password',
                    type='negative'
                )
                return

            app.storage.user.pop('is_admin',None)
            app.storage.user.pop('admin_username',None)
            app.storage.user.pop('session_version', None)

            ui.notify(
                'Password changed. Please log in again',
                type='positive'
            )

            ui.navigate.to('/admin/login')

        ui.button(
            'Change Password',
            on_click=save_password
        ).classes('w-full')

        ui.button('Back to Dashboard',on_click=lambda:ui.navigate.to('/admin')).props('outline').classes('w-full')

@ui.page('/admin/setup')
def admin_setup():

    apply_theme()

    if admin_exists():
        ui.navigate.to('/admin/login')
        return

    with ui.card().classes('auth-card gap-4'):

        ui.label('VeggieMart Admin Setup').classes(
            'text-2xl font-bold text-green-700'
        )

        ui.label(
            'Create your administrator account'
        ).classes('text-gray-500')

        setup_key = ui.input(
            'Setup Key',
            password=True,
            password_toggle_button=True
        ).classes('w-full')

        username = ui.input(
            'Username'
        ).classes('w-full')

        password = ui.input(
            'Password',
            password=True,
            password_toggle_button=True
        ).classes('w-full')

        confirm_password = ui.input(
            'Confirm Password',
            password=True,
            password_toggle_button=True
        ).classes('w-full')

        def setup_account():

            expected_key = os.getenv('ADMIN_SETUP_KEY')

            if not expected_key:
                ui.notify(
                    'Admin setup is not configured',
                    type='negative'
                )
                return

            if not hmac.compare_digest(
                (setup_key.value or '').encode('utf-8'),
                expected_key.encode('utf-8')
            ):
                ui.notify(
                    'Invalid setup key',
                    type='negative'
                )
                return

            if password.value != confirm_password.value:
                ui.notify(
                    'Passwords do not match',
                    type='negative'
                )
                return

            try:
                create_admin_user(
                    username.value or '',
                    password.value or ''
                )

            except ValueError as error:
                ui.notify(str(error), type='negative')
                return

            except Exception:
                ui.notify(
                    'Unable to create admin account',
                    type='negative'
                )
                return

            ui.notify(
                'Admin account created successfully!',
                type='positive'
            )

            ui.navigate.to('/admin/login')

        ui.button(
            'Create Admin Account',
            on_click=setup_account
        ).classes('w-full')


@ui.page('/')
def home():

    ui.add_head_html(
        '<link rel="stylesheet" href="/static/style.css">'
    )

    ui.colors(
        primary='#166534',
        positive='#16a34a',
        secondary='#22c55e'
    )

    with ui.column().classes(
        'w-full min-h-screen items-center bg-green-50 p-4 gap-5'
    ):

        # Header
        with ui.row().classes(
            'w-full max-w-md items-center justify-between'
        ):

            with ui.row().classes('items-center gap-2'):
                ui.icon('eco').classes('text-3xl text-green-800')
                ui.label('VeggieMart').classes('brand-title')

            ui.link(
                'Admin Login',
                '/admin/login'
            ).classes('text-sm text-gray-500')

        # Welcome image
        with ui.column().classes('w-full max-w-md gap-3'):

            if (BASE_DIR / 'static/images/welcome.jpg').is_file():

                ui.image(
                    '/static/images/welcome.jpg'
                ).classes('w-full h-56 rounded-2xl').props(
                    'fit=cover'
                )

            else:

                with ui.row().classes(
                    'w-full h-40 bg-green-100 rounded-2xl '
                    'items-center justify-center'
                ):
                    ui.icon('eco').classes(
                        'text-7xl text-green-700'
                    )

            ui.label('FRESH • LOCAL • EVERYDAY').classes(
                'text-xs font-bold tracking-widest '
                'text-green-700 self-center'
            )

            ui.label('Freshness starts here.').classes(
                'page-title self-center text-center'
            )

            ui.label(
                'Your favourite vegetables, just a few taps away.'
            ).classes('subtitle text-center self-center')

        # Customer details
        with ui.card().classes(
            'veggie-card w-full max-w-md gap-4'
        ):

            ui.label("Let's get shopping").classes(
                'text-2xl font-bold'
            )

            ui.label(
                'Enter your details to get started.'
            ).classes('subtitle')

            name_input = ui.input(
                'Your Name',
                placeholder='Enter your name'
            ).props('outlined rounded').classes('w-full')

            place_input = ui.input(
                'Your Place',
                placeholder='Enter your locality'
            ).props('outlined rounded').classes('w-full')

            def start_shopping():

                name = (name_input.value or '').strip()
                place = (place_input.value or '').strip()

                if not name or not place:
                    ui.notify(
                        'Please enter your name and place',
                        type='warning'
                    )
                    return

                app.storage.user['customer_name'] = name
                app.storage.user['customer_place'] = place
                app.storage.user['cart'] = []
                app.storage.user.pop('last_order_id', None)

                ui.navigate.to('/shop')

            ui.button(
                'Start Shopping',
                on_click=start_shopping,
                icon='arrow_forward'
            ).classes('primary-button w-full')

            ui.label(
                'No account or password required'
            ).classes('text-xs text-gray-500 self-center')

            ui.label(
                'Your name and place are saved with your order.'
            ).classes('text-xs text-gray-500 text-center w-full')

        # Footer
        ui.label(
            'VeggieMart · Fresh vegetables every day'
        ).classes('text-xs text-gray-500 text-center')

@ui.page('/admin')
def admin_page():

    if not require_admin():
        return

    apply_theme()

    with ui.column().classes(
        'w-full min-h-screen bg-green-50 gap-4'
    ):

        # HEADER
        with ui.row().classes(
            'w-full items-center justify-between '
            'px-4 py-4 bg-white shadow-sm'
        ):

            with ui.row().classes('items-center gap-2'):

                ui.icon('eco').classes(
                    'text-4xl text-green-800'
                )

                with ui.column().classes('gap-0'):

                    ui.label('VeggieMart').classes(
                        'brand-title'
                    )

                    ui.label('Admin workspace').classes(
                        'subtitle'
                    )

            ui.button(
                'Logout',
                icon='logout',
                on_click=admin_logout
            ).props('outline no-caps').classes(
                'rounded-xl'
            )

        # DASHBOARD NAVIGATION
        with ui.column().classes(
            'w-full max-w-6xl self-center px-4 gap-4'
        ):

            ui.label('Dashboard').classes('page-title')

            ui.label(
                'Manage your shop from one place.'
            ).classes('subtitle')

            with ui.element('div').classes(
                'w-full grid grid-cols-1 '
                'sm:grid-cols-2 gap-4'
            ):

                with ui.card().classes(
                    'veggie-card w-full gap-3'
                ):

                    ui.icon('shopping_basket').classes(
                        'text-4xl text-green-700'
                    )

                    ui.label('Incoming Orders').classes(
                        'text-xl font-bold text-green-900'
                    )

                    ui.label(
                        'View and process customer orders.'
                    ).classes('subtitle')

                    ui.button(
                        'View Orders',
                        icon='arrow_forward',
                        on_click=lambda: ui.navigate.to(
                            '/admin/orders'
                        )
                    ).classes('primary-button w-full')

                with ui.card().classes(
                    'veggie-card w-full gap-3'
                ):

                    ui.icon('history').classes(
                        'text-4xl text-green-700'
                    )

                    ui.label('Purchase History').classes(
                        'text-xl font-bold text-green-900'
                    )

                    ui.label(
                        'Review orders and sales performance.'
                    ).classes('subtitle')

                    ui.button(
                        'Purchase History',
                        icon='arrow_forward',
                        on_click=lambda: ui.navigate.to(
                            '/admin/history'
                        )
                    ).classes('primary-button w-full')

            with ui.card().classes(
                'veggie-card w-full gap-3'
            ):

                ui.label('Account Settings').classes(
                    'text-lg font-bold text-green-900'
                )

                with ui.row().classes('w-full gap-3'):

                    ui.button(
                        'Change Password',
                        icon='lock',
                        on_click=lambda: ui.navigate.to(
                            '/admin/change-password'
                        )
                    ).props('outline no-caps')

                    ui.button(
                        'Recovery Email',
                        icon='email',
                        on_click=lambda: ui.navigate.to(
                            '/admin/recovery-email'
                        )
                    ).props('outline no-caps')


        # ---------------- MAIN CONTENT ----------------

        with ui.column().classes(
            'w-full items-center px-6 py-10 gap-8'
        ):

            ui.label(
                'Vegetable Management'
            ).classes(
                'text-4xl font-bold text-green-800'
            )

            # ==================================================
            # FUNCTION: CHANGE ACTIVE / INACTIVE STATUS
            # ==================================================

            def change_status(vegetable_id, status):

                if not require_admin():
                    return

                set_vegetable_active(
                    vegetable_id,
                    status
                )

                ui.notify(
                    'Vegetable status updated',
                    type='positive'
                )

                vegetable_list.refresh()

            # ==================================================
            # FUNCTION: EDIT VEGETABLE
            # ==================================================

            def open_edit_dialog(vegetable):

                if not require_admin():
                    return

                vegetable_id = vegetable[0]
                current_name = vegetable[1]
                current_unit = vegetable[2]

                with ui.dialog() as dialog:

                    with ui.card().classes(
                        'w-96 p-6 rounded-xl'
                    ):

                        ui.label(
                            'Edit Vegetable'
                        ).classes(
                            'text-2xl font-semibold'
                        )

                        edit_name = ui.input(
                            'Vegetable Name',
                            value=current_name
                        ).classes(
                            'w-full'
                        )

                        edit_unit = ui.select(
                            ['kg', 'gram', 'piece', 'bunch'],
                            label='Unit',
                            value=current_unit
                        ).classes(
                            'w-full'
                        )

                        def save_changes():

                            if not require_admin():
                                return

                            name = edit_name.value
                            unit = edit_unit.value

                            if not name or not unit:

                                ui.notify(
                                    'Name and unit are required',
                                    type='negative'
                                )

                                return

                            try:

                                update_vegetable(
                                    vegetable_id,
                                    name.strip(),
                                    unit
                                )

                                ui.notify(
                                    'Vegetable updated successfully',
                                    type='positive'
                                )

                                dialog.close()

                                vegetable_list.refresh()

                            except Exception as error:

                                ui.notify(
                                    f'Could not update vegetable: {error}',
                                    type='negative'
                                )

                        with ui.row().classes(
                            'w-full justify-end gap-2 mt-4'
                        ):

                            ui.button(
                                'Cancel',
                                on_click=dialog.close
                            ).props(
                                'flat'
                            )

                            ui.button(
                                'Save Changes',
                                on_click=save_changes
                            ).classes(
                                'bg-green-600 text-white'
                            )

                dialog.open()

            # ==================================================
            # ADD VEGETABLE FORM
            # ==================================================

            with ui.card().classes(
                'veggie-card w-full max-w-lg gap-4'
            ):

                ui.label(
                    'Add Vegetable'
                ).classes(
                    'green-400 text-2xl font-semibold '
                )

                name_input = ui.input(
                    'Vegetable Name'
                ).props('outlined rounded').classes('w-full')

                unit_input = ui.select(
                    ['kg', 'gram', 'piece', 'bunch'],
                    label='Unit'
                ).props('outlined rounded').classes('w-full')

                def save_vegetable():

                    if not require_admin():
                        return

                    name = name_input.value
                    unit = unit_input.value

                    if not name or not unit:

                        ui.notify(
                            'Please enter vegetable name and unit',
                            type='negative'
                        )

                        return

                    try:

                        add_vegetable(
                            name.strip(),
                            unit
                        )

                        ui.notify(
                            'Vegetable added successfully',
                            type='positive'
                        )

                        name_input.value = ''
                        unit_input.value = None

                        vegetable_list.refresh()

                    except Exception as error:

                        ui.notify(
                            f'Could not add vegetable: {error}',
                            type='negative'
                        )

                ui.button(
                    'Add Vegetable',
                    on_click=save_vegetable
                ).classes(
                    'w-full bg-green-600 text-white mt-4'
                )

                        # ==================================================
            # VEGETABLE MANAGEMENT SEARCH
            # ==================================================

            ui.label('Vegetables').classes('page-title')

            vegetable_search = ui.input(
                placeholder='Search vegetables...'
            ).props('outlined rounded clearable').classes(
                'w-full max-w-2xl'
            )

            vegetable_filter = ui.select(
                ['All', 'Active', 'Inactive'],
                value='All',
                label='Filter by status'
            ).props('outlined rounded').classes(
                'w-full max-w-2xl'
            )

            @ui.refreshable
            def vegetable_list():

                if not require_admin():
                    return

                rows = get_vegetables()

                search = (
                    vegetable_search.value or ''
                ).strip().lower()

                selected_status = vegetable_filter.value

                rows = [
                    vegetable for vegetable in rows
                    if search in vegetable[1].lower()
                    and (
                        selected_status == 'All'
                        or (
                            selected_status == 'Active'
                            and vegetable[3] == 1
                        )
                        or (
                            selected_status == 'Inactive'
                            and vegetable[3] == 0
                        )
                    )
                ]

                with ui.column().classes(
                    'w-full max-w-2xl gap-3'
                ):

                    ui.label(
                        f'{len(rows)} vegetables found'
                    ).classes('subtitle')

                    if not rows:
                        ui.label(
                            'No matching vegetables found.'
                        ).classes('text-gray-500')
                        return

                    for vegetable in rows:

                        vegetable_id = vegetable[0]
                        name = vegetable[1]
                        unit = vegetable[2]
                        active = vegetable[3]

                        with ui.card().classes(
                            'veggie-card w-full'
                        ):

                            with ui.row().classes(
                                'w-full items-center justify-between'
                            ):

                                with ui.column().classes('gap-1'):

                                    ui.label(name.title()).classes(
                                        'text-lg font-semibold'
                                    )

                                    ui.label(f'Unit: {unit}').classes(
                                        'text-gray-500'
                                    )

                                    ui.label(
                                        'Active' if active == 1
                                        else 'Inactive'
                                    ).classes(
                                        'text-green-600 font-semibold'
                                        if active == 1
                                        else 'text-red-500 font-semibold'
                                    )

                                with ui.row().classes(
                                    'gap-2 items-center'
                                ):

                                    ui.button(
                                        'Edit',
                                        on_click=lambda v=vegetable:
                                            open_edit_dialog(v)
                                    ).props('outline')

                                    if active == 1:

                                        ui.button(
                                            'Deactivate',
                                            on_click=lambda vid=vegetable_id:
                                                change_status(vid, 0)
                                        ).props(
                                            'outline color=negative'
                                        )

                                    else:

                                        ui.button(
                                            'Activate',
                                            on_click=lambda vid=vegetable_id:
                                                change_status(vid, 1)
                                        ).props(
                                            'outline color=positive'
                                        )

            vegetable_search.on_value_change(
                lambda _: vegetable_list.refresh()
            )

            vegetable_filter.on_value_change(
                lambda _: vegetable_list.refresh()
            )

            vegetable_list()

            # ==================================================
            # TODAY'S STOCK SEARCH
            # ==================================================

            ui.separator().classes('w-full max-w-3xl')

            ui.label("Today's Stock").classes('page-title')

            ui.label(
                "Set today's price and availability"
            ).classes('subtitle')

            stock_search = ui.input(
                placeholder="Search today's vegetables..."
            ).props('outlined rounded clearable').classes(
                'w-full max-w-3xl'
            )

            stock_filter = ui.select(
                ['All', 'Available', 'Unavailable'],
                value='All',
                label='Filter by availability'
            ).props('outlined rounded').classes(
                'w-full max-w-3xl'
            )

            @ui.refreshable
            def today_stock_section():

                if not require_admin():
                    return

                rows = get_today_stock()

                search = (
                    stock_search.value or ''
                ).strip().lower()

                selected_status = stock_filter.value

                rows = [
                    row for row in rows
                    if search in row[1].lower()
                    and (
                        selected_status == 'All'
                        or (
                            selected_status == 'Available'
                            and row[4] == 1
                        )
                        or (
                            selected_status == 'Unavailable'
                            and row[4] != 1
                        )
                    )
                ]

                with ui.column().classes(
                    'w-full max-w-3xl gap-4'
                ):

                    ui.label(
                        f'{len(rows)} vegetables found'
                    ).classes('subtitle')

                    if not rows:

                        ui.label(
                            'No matching vegetables found.'
                        ).classes('text-gray-500')

                        return

                    for row in rows:

                        vegetable_id = row[0]
                        name = row[1]
                        unit = row[2]
                        current_price = row[3]
                        current_available = row[4]

                        with ui.card().classes(
                            'veggie-card w-full'
                        ):

                            with ui.row().classes(
                                'w-full items-center '
                                'justify-between gap-4'
                            ):

                                with ui.column().classes('gap-1'):

                                    ui.label(name.title()).classes(
                                        'text-xl font-semibold'
                                    )

                                    ui.label(f'Unit: {unit}').classes(
                                        'text-gray-500'
                                    )

                                price_input = ui.number(
                                    label='Today Price',
                                    value=current_price,
                                    min=0,
                                    step=1
                                ).props('outlined').classes('w-40')

                                available_switch = ui.switch(
                                    'Available',
                                    value=current_available == 1
                                )

                                def save_stock(
                                    vegetable_id=vegetable_id,
                                    price_input=price_input,
                                    available_switch=available_switch
                                ):

                                    if not require_admin():
                                        return

                                    price = price_input.value

                                    if price is None:

                                        ui.notify(
                                            'Please enter the price',
                                            type='negative'
                                        )

                                        return

                                    available = (
                                        1 if available_switch.value
                                        else 0
                                    )

                                    try:

                                        set_daily_stock(
                                            vegetable_id,
                                            price,
                                            available
                                        )

                                        ui.notify(
                                            "Today's stock updated",
                                            type='positive'
                                        )

                                        today_stock_section.refresh()

                                    except Exception as error:

                                        ui.notify(
                                            f'Could not update stock: {error}',
                                            type='negative'
                                        )

                                ui.button(
                                    'Save',
                                    icon='save',
                                    on_click=save_stock
                                ).classes('primary-button')

            stock_search.on_value_change(
                lambda _: today_stock_section.refresh()
            )

            stock_filter.on_value_change(
                lambda _: today_stock_section.refresh()
            )

            today_stock_section()

def get_vegetable_image(name):

    filename = name.strip().lower().replace(' ', '_') + '.jpg'

    image_path = BASE_DIR / 'static' / 'images' / filename

    if image_path.is_file():
        return f'/static/images/{filename}'

    return None


# Shop Page

@ui.page('/shop')
def shop_page():

    if not require_customer():
        return

    apply_theme()

    if 'cart' not in app.storage.user:
        app.storage.user['cart'] = []

    with ui.column().classes(
        'w-full min-h-screen bg-green-50 items-center gap-4'
    ):

        # ---------- HEADER ----------

        with ui.row().classes(
            'w-full items-center justify-between '
            'bg-white shadow-sm px-4 py-3'
        ):

            with ui.row().classes('items-center gap-2'):

                ui.icon('eco').classes(
                    'text-3xl text-green-800'
                )

                ui.label('VeggieMart').classes('brand-title')

            cart_button = ui.button(
                f"Cart ({len(app.storage.user['cart'])})",
                on_click=lambda: ui.navigate.to('/cart'),
                icon='shopping_cart'
            ).classes('primary-button')

        # ---------- MAIN CONTENT ----------

        with ui.column().classes(
            'w-full max-w-6xl px-4 py-4 gap-4'
        ):

            ui.label(
                f"Hello, {app.storage.user['customer_name']}!"
            ).classes('page-title')

            ui.label(
                "Discover what's fresh today."
            ).classes('subtitle')

            search_input = ui.input(
                placeholder='Search vegetables...'
            ).props('outlined rounded').classes('w-full')

            ui.label("Today's fresh picks").classes(
                'text-xl font-bold text-green-800'
            )

            # ---------- ADD TO CART ----------

            def add_to_cart(
                stock_id, vegetable_id, name, unit, price
            ):

                if not require_customer():
                    return

                cart = app.storage.user.get('cart', [])

                already_added = any(
                    item['vegetable_id'] == vegetable_id
                    for item in cart
                )

                if already_added:
                    ui.notify(
                        f'{name} is already in your cart',
                        type='warning'
                    )
                    return

                cart.append({
                    'stock_id': stock_id,
                    'vegetable_id': vegetable_id,
                    'name': name,
                    'unit': unit,
                    'price': price,
                    'quantity': 1,
                    'selected_unit': unit
                })

                app.storage.user['cart'] = cart

                cart_button.set_text(
                    f'Cart ({len(cart)})'
                )

                ui.notify(
                    f'{name} added to cart',
                    type='positive'
                )

            # ---------- PRODUCT LIST ----------

            @ui.refreshable
            def product_list():

                vegetables = get_available_vegetables_today()

                search = (
                    search_input.value or ''
                ).strip().lower()

                filtered = [
                    vegetable for vegetable in vegetables
                    if search in vegetable[2].lower()
                ]

                if not filtered:

                    ui.label(
                        'No vegetables found.'
                    ).classes('subtitle self-center')

                    return

                with ui.element('div').classes(
                    'w-full grid grid-cols-2 '
                    'md:grid-cols-3 lg:grid-cols-4 gap-3'
                ):

                    for vegetable in filtered:

                        stock_id, vegetable_id, name, unit, price = vegetable

                        with ui.card().classes(
                            'veggie-card w-full min-w-0 gap-2'
                        ):

                            image_path = get_vegetable_image(name)

                            if image_path:

                                ui.image(image_path).classes(
                                    'product-image'
                                ).props('fit=cover')

                            else:

                                with ui.row().classes(
                                    'product-image bg-green-100 '
                                    'items-center justify-center'
                                ):

                                    ui.icon('eco').classes(
                                        'text-5xl text-green-600'
                                    )

                            ui.label(name.title()).classes(
                                'text-lg font-bold text-green-900 '
                                'break-words'
                            )

                            ui.label(
                                f'₹{price:.2f} / {unit}'
                            ).classes(
                                'text-lg font-semibold text-green-700'
                            )

                            ui.label(
                                'Available today'
                            ).classes('text-xs text-green-600')

                            ui.button(
                                'Add to Cart',
                                icon='add',
                                on_click=lambda v=vegetable:
                                    add_to_cart(*v)
                            ).classes('primary-button w-full')

            search_input.on_value_change(
                lambda _: product_list.refresh()
            )

            product_list()




@ui.page('/cart')
def cart_page():

    if not require_customer():
        return

    ui.add_head_html(
        '<link rel="stylesheet" href="/static/style.css">'
    )

    ui.colors(
        primary='#166534',
        positive='#16a34a',
        secondary='#22c55e'
    )

    cart = app.storage.user.get('cart', [])

    def save_cart_quantity(vegetable_id,quantity,selected_unit):

        cart=app.storage.user.get('cart',[])

        for item in cart:
            if item['vegetable_id']==vegetable_id:
                item['quantity']=quantity
                item['selected_unit']=selected_unit
                break

        app.storage.user['cart']=cart

    def remove_from_cart(vegetable_id):

        cart=app.storage.user.get('cart',[])

        updated_cart=[
            item for item in cart
            if item['vegetable_id']!=vegetable_id
        ]

        app.storage.user['cart']=updated_cart

        ui.notify('Vegetable removed from the cart',
                  type='positive')

        ui.navigate.to('/cart')

    with ui.column().classes(
        'w-full min-h-screen bg-green-50'
    ):

        # ---------- HEADER ----------

        with ui.row().classes(
            'w-full items-center justify-between '
            'px-4 py-3 bg-white shadow-sm'
        ):

            ui.button(
                icon='arrow_back',
                on_click=lambda: ui.navigate.to('/shop')
            ).props('flat round').classes('text-green-800')

            ui.label('Your Basket').classes('brand-title')

            ui.icon('shopping_basket').classes(
                'text-3xl text-green-800'
            )

        # ---------- CART CONTENT ----------

        with ui.column().classes(
            'w-full items-center px-4 py-5 gap-4'
        ):

            ui.label('Review your fresh picks').classes(
                'page-title'
            )

            if not cart:
                ui.label('Your cart is empty').classes(
                    'text-gray-500 text-lg'
                )

            else:

                item_totals = {}
                grand_total_label = None

                def update_grand_total():
                    total = sum(item_totals.values())

                    if grand_total_label is not None:
                        grand_total_label.set_text(
                            f'Grand Total: ₹{total:.2f}'
                        )

                with ui.column().classes(
                    'w-full max-w-2xl gap-3'
                ):

                    for item in cart:

                        vegetable_id = item['vegetable_id']
                        price = item['price']

                        saved_quantity=item.get('quantity',1)
                        saved_unit=item.get('selected_unit',item['unit'])

                        if item['unit']=='kg' and saved_unit=='grams':
                            initial_total=(saved_quantity or 0) /1000 * price
                        else:
                            initial_total=(saved_quantity or 0)*price

                        item_totals[vegetable_id]=initial_total

                        with ui.card().classes(
                            'veggie-card w-full gap-4'
                        ):

                            # ---------- NAME AND PRICE ----------

                            image_path = get_vegetable_image(item['name'])

                            if image_path:
                                ui.image(image_path).classes(
                                    'w-28 h-24 rounded-xl'
                                ).props('fit=cover')

                            else:
                                with ui.row().classes(
                                    'w-28 h-24 bg-green-100 rounded-xl '
                                    'items-center justify-center'
                                ):
                                    ui.icon('eco').classes(
                                        'text-4xl text-green-700'
                                    )

                            with ui.row().classes(
                                'w-full items-center justify-between'
                            ):
                                ui.label(item['name']).classes(
                                    'text-xl font-semibold text-green-700'
                                )

                                ui.label(
                                    f"₹{price:.2f} per {item['unit']}"
                                ).classes(
                                    'text-lg text-gray-700'
                                )

                            # ---------- QUANTITY ----------

                            if item['unit'] == 'kg':

                                with ui.row().classes(
                                    'w-full items-center gap-4'
                                ):

                                    quantity = ui.number(
                                        'Quantity',
                                        value=item.get('quantity',1),
                                        min=500 if item.get('selected_unit','kg')=='grams' else 1
                                    ).classes('w-40')

                                    quantity_unit = ui.select(
                                        ['kg', 'grams'],
                                        value=item.get('selected_unit','kg'),
                                        label='Unit'
                                    ).classes('w-40')

                            else:

                                quantity = ui.number(
                                    f"Quantity ({item['unit']})",
                                    value=item.get('quantity',1),
                                    min=1,
                                    step=1,
                                    precision=0
                                ).classes('w-40')

                                quantity_unit = None

                            #---------Remove button-------

                            ui.button(
                                'Remove',
                                icon='delete_outline',
                                on_click=lambda vegetable_id=vegetable_id:
                                    remove_from_cart(vegetable_id)
                            ).props('flat color=negative').classes(
                                'self-end'
                            )

                            # ---------- ITEM TOTAL ----------

                            item_total = ui.label(
                                f'Item Total: ₹{initial_total:.2f}'
                            ).classes(
                                'text-lg font-semibold text-green-700'
                            )

                            # ---------- CALCULATION ----------

                            def calculate_total(
                                quantity=quantity,
                                quantity_unit=quantity_unit,
                                price=price,
                                vegetable_id=vegetable_id,
                                item_total=item_total,
                                base_unit=item['unit']
                            ):

                                value = quantity.value

                                if value is None:
                                    total = 0

                                elif base_unit == 'kg':

                                    if quantity_unit.value == 'grams':
                                        minimum = 500
                                        quantity_in_kg = value / 1000
                                    else:
                                        minimum = 1
                                        quantity_in_kg = value

                                    total = (
                                        quantity_in_kg * price
                                        if value >= minimum else 0
                                    )

                                else:

                                    total = (
                                        value * price
                                        if value >= 1
                                        and float(value).is_integer()
                                        else 0
                                    )

                                item_totals[vegetable_id] = total

                                save_cart_quantity(
                                    vegetable_id,
                                    quantity.value,
                                    quantity_unit.value if quantity_unit is not None else base_unit
                                )

                                item_total.set_text(
                                    f'Item Total: ₹{total:.2f}'
                                )

                                update_grand_total()

                            # ---------- EVENTS ----------

                            quantity.on(
                                'update:model-value',
                                lambda e, fn=calculate_total: fn()
                            )

                            if quantity_unit is not None:

                                def change_unit(
                                    quantity=quantity,
                                    quantity_unit=quantity_unit
                                ):

                                    if quantity_unit.value == 'grams':
                                        quantity.props('min=500')
                                        quantity.value = 500
                                    else:
                                        quantity.props('min=1')
                                        quantity.value = 1

                                quantity_unit.on(
                                    'update:model-value',
                                    lambda e, fn=change_unit: fn()
                                )

                                quantity_unit.on(
                                    'update:model-value',
                                    lambda e, fn=calculate_total: fn()
                                )

                    # ---------- GRAND TOTAL ----------

                    with ui.card().classes(
                        'veggie-card w-full bg-green-100'
                    ):

                        grand_total_label = ui.label(
                            f"Grand Total: ₹{sum(item_totals.values()):.2f}"
                        ).classes(
                            'text-2xl font-bold text-green-800'
                        )


                    #------------PLACE ORDER FUNCTION--------
                    with ui.card().classes('veggie-card w-full max-w-lg gap-3'):
                        ui.label('Checkout').classes('text-xl font-bold')

                        ui.label(
                            f'Customer: {app.storage.user['customer_name']}'
                        ).classes('text-lg font-semibold')

                        ui.label(
                            f'Place: {app.storage.user['customer_place']}'
                        ).classes('text-gray-600')

                        def submit_order():

                            if not require_customer():
                                return

                            name = app.storage.user['customer_name']
                            place = app.storage.user['customer_place']

                            cart = app.storage.user.get('cart', [])

                            if not cart:
                                ui.notify(
                                    'Your cart is empty',
                                    type='warning'
                                )
                                return

                            try:
                                order_id = place_order(name, place, cart)

                            except ValueError as error:
                                ui.notify(
                                    str(error),
                                    type='negative'
                                )
                                return

                            except Exception as error:
                                print('Database error:', repr(error))
                                ui.notify(
                                    'Unable to place order. Please try again',
                                    type='negative'
                                )
                                return

                            app.storage.user['cart'] = []

                            app.storage.user['last_order_id']=order_id
                            app.storage.user['cart']=[]

                            ui.navigate.to('/order-confirmation')

                        ui.button(
                            'Place Order',
                            on_click=submit_order,
                            icon='arrow_forward'
                        ).classes('primary-button w-full')

                          
@ui.page('/order-confirmation')
def order_confirmation():

    if not require_customer():
        return

    ui.add_head_html(
        '<link rel="stylesheet" href="/static/style.css">'
    )

    ui.colors(
        primary='#166534',
        positive='#16a34a',
        secondary='#22c55e'
    )

    order_id = app.storage.user.get('last_order_id')

    if order_id is None:
        ui.navigate.to('/shop')
        return

    name = app.storage.user['customer_name']
    place = app.storage.user['customer_place']

    with ui.column().classes(
        'w-full min-h-screen items-center '
        'justify-center bg-green-50 p-4 gap-5'
    ):

        # BRAND HEADER
        with ui.row().classes('items-center gap-2'):

            ui.icon('eco').classes(
                'text-3xl text-green-800'
            )

            ui.label('VeggieMart').classes('brand-title')

        # CONFIRMATION CARD
        with ui.card().classes(
            'veggie-card w-full max-w-md items-center gap-4'
        ):

            with ui.row().classes(
                'w-24 h-24 rounded-full bg-green-100 '
                'items-center justify-center'
            ):

                ui.icon('check_circle').classes(
                    'text-6xl text-green-700'
                )

            ui.label('Order confirmed!').classes(
                'page-title text-center'
            )

            ui.label(
                'Thank you for shopping with us.'
            ).classes('subtitle text-center')

            # ORDER NUMBER
            with ui.column().classes(
                'w-full bg-green-50 rounded-xl '
                'items-center p-5 gap-2'
            ):

                ui.label('YOUR ORDER NUMBER').classes(
                    'text-xs font-bold tracking-widest '
                    'text-green-700'
                )

                ui.label(f'#{order_id:03d}').classes(
                    'text-4xl font-bold text-green-900'
                )

                ui.label(
                    'Keep this number for reference.'
                ).classes('subtitle')

            # CUSTOMER DETAILS
            with ui.row().classes(
                'w-full items-center justify-between'
            ):

                with ui.row().classes('items-center gap-2'):
                    ui.icon('person').classes('text-green-700')
                    ui.label('Customer').classes('subtitle')

                ui.label(name).classes('font-semibold break-words')

            with ui.row().classes(
                'w-full items-center justify-between'
            ):

                with ui.row().classes('items-center gap-2'):
                    ui.icon('location_on').classes('text-green-700')
                    ui.label('Place').classes('subtitle')

                ui.label(place).classes('font-semibold break-words')

            ui.separator()

            # ORDER STATUS
            with ui.row().classes(
                'w-full items-center gap-3'
            ):

                ui.icon('shopping_basket').classes(
                    'text-3xl text-green-700'
                )

                with ui.column().classes('flex-1 gap-1'):

                    ui.label('Order received').classes(
                        'font-bold text-green-800'
                    )

                    ui.label(
                        'Your order has been sent to the '
                        'shop for processing.'
                    ).classes('subtitle')

            # NAVIGATION
            ui.button(
                'Continue Shopping',
                icon='arrow_forward',
                on_click=lambda: ui.navigate.to('/shop')
            ).classes('primary-button w-full')

            def finish_shopping():

                app.storage.user.pop('customer_name', None)
                app.storage.user.pop('customer_place', None)
                app.storage.user.pop('last_order_id', None)
                app.storage.user['cart'] = []

                ui.navigate.to('/')

            ui.button(
                'Back to Home',
                icon='home',
                on_click=finish_shopping
            ).props('outline no-caps').classes(
                'w-full rounded-xl'
            )

        # FOOTER
        ui.label(
            'Fresh vegetables. Happy customers.'
        ).classes('subtitle text-center')

@ui.page('/admin/orders')
def admin_orders():

    if not require_admin():
        return

    apply_theme()
    



    with ui.row().classes(
        'w-full items-center justify-between '
        'bg-white shadow-sm px-4 py-4'
    ):

        ui.button(
            icon='arrow_back',
            on_click=lambda: ui.navigate.to('/admin')
        ).props('flat round')

        ui.label('Incoming Orders').classes('brand-title')

        ui.button(
            icon='refresh',
            on_click=lambda: ui.navigate.reload()
        ).props('flat round')

    ui.label(
        'Manage customer orders in arrival order.'
    ).classes('subtitle px-4')

    orders=get_orders()

    if not orders:
        ui.label('No pending orders').classes(
            'text-gray-500 mt-4'
        )
        return

    for order in orders:
        order_id, customer_name, customer_place, order_date, total, status = order

        with ui.card().classes(
            'veggie-card w-full max-w-2xl self-center mt-4 gap-3'
        ):

            with ui.row().classes(
                'w-full items-center justify-between'
            ):

                ui.label(f'Order #{order_id:03d}').classes(
                    'text-xl font-bold text-green-900'
                )

                ui.badge(
                    status,
                    color='orange' if status == 'Pending' else 'blue'
                ).classes('p-2 rounded-lg')

            ui.label(f'Customer: {customer_name}')
            ui.label(f'Place: {customer_place or "Not recorded"}')
            ui.label(f'Date: {order_date}')
            ui.label(f'Total: ₹{total:.2f}')

            ui.separator()

            ui.label('Ordered Vegetables').classes(
                'text-md font-semibold mt-2'
            )

            items=get_order_items(order_id)

            if not items:
                ui.label('No items found').classes('text-gray-500')

            else:
                for item in items:
                    vegetable_name,quantity,unit,price,subtotal=item

                    with ui.row().classes(
                        'w-full justify-between items-center'
                    ):
                        ui.label(
                            f'{vegetable_name}-{quantity:g}{unit}'
                        )
                        ui.label(
                            f'₹{subtotal:.2f}'
                        )


            ui.separator()

            def change_status(new_status,selected_order_id=order_id):

                if not require_admin():
                    return
                
                try:
                    update_order_status(selected_order_id,new_status)

                    ui.notify(
                        f'Order #{selected_order_id} marked as {new_status}',type='positive'
                    )

                    ui.navigate.to('/admin/orders')

                except ValueError as error:
                    ui.notify(str(error),type='negative')

                except Exception as error:
                    ui.notify(
                        'Unable to update order status',
                        type='negative'
                    )

            if status == 'Pending':
                ui.button(
                    'Start Preparing',
                    on_click=lambda fn=change_status: fn('Preparing'),
                    icon='restaurant'
                ).classes('primary-button w-full')

            elif status == 'Preparing':
                ui.button(
                    'Mark Completed',
                    on_click=lambda fn=change_status: fn('Completed'),
                    icon='check_circle'
                ).classes('primary-button w-full')



@ui.page('/admin/history')
def admin_history():

    if not require_admin():
        return

    apply_theme()

    with ui.row().classes(
        'w-full items-center bg-white shadow-sm px-4 py-4'
    ):

        ui.button(
            icon='arrow_back',
            on_click=lambda: ui.navigate.to('/admin')
        ).props('flat round')

        ui.label('Purchase History').classes('brand-title')

    ui.label(
        'Review your orders and sales performance.'
    ).classes('subtitle px-4')


    filter_type=ui.select(
        ['Daily','Weekly','Monthly'],
        value='Monthly',
        label='Filter By'
    )

    selected_date=ui.date(
        value=date.today().isoformat()
    )

    summary_container=ui.row().classes('w-full gap-4 mt-4')
    orders_container=ui.column().classes('w-full')
    

    def load_history():

        if not require_admin():
            return


        orders_container.clear()
        chosen_date=date.fromisoformat(selected_date.value)

        if filter_type.value=='Daily':
            start=chosen_date
            end=start+timedelta(days=1)
        elif filter_type.value=='Weekly':
            start=chosen_date-timedelta(
                days=chosen_date.weekday()
            )
            end=start+timedelta(days=7)

        else:

            start=chosen_date.replace(day=1)

            if start.month==12:
                end=date(start.year+1,1,1)

            else:
                end=date(start.year,start.month+1,1)



        orders=get_filtered_order_history(
            start.isoformat(),
            end.isoformat()
        )

        total_orders,total_revenue,average_order_value=get_sales_summary(
            start.isoformat(),
            end.isoformat()
        )

        summary_container.clear()

        with summary_container:
            with ui.card().classes('veggie-card flex-1 min-w-40'):
                ui.label("Total Orders").classes('text-gray-500')
                ui.label(str(total_orders)).classes('text-2xl font-bold text-green-800')

            with ui.card().classes('veggie-card flex-1 min-w-40'):
                ui.label('Total Revenue').classes('text-gray-500')
                ui.label(f'₹{total_revenue:.2f}').classes('text-2xl font-bold text-green-800')

            with ui.card().classes('veggie-card flex-1 min-w-40'):
                ui.label('Average Order Value').classes('text-gray-500')
                ui.label(f'₹{average_order_value:.2f}').classes('text-2xl font-bold text-green-800')



        with orders_container:

            if not orders:
                ui.label(
                    'No orders found for this period'
                ).classes('text-gray-500 mt-4')

                return

            for order in orders:

                order_id,customer_name,customer_place,order_date,total,status=order

                with ui.card().classes('veggie-card w-full max-w-3xl self-center mt-3'):

                    ui.label(f'Order #{order_id}').classes(
                        'text-lg font-bold'
                    )

                    ui.label(f'Customer: {customer_name.title()}')
                    ui.label(f'Place: {(customer_place or "Not recorded").title()}')
                    formatted_date = datetime.fromisoformat(order_date).strftime('%d %b %Y, %I:%M %p')
                    ui.label(f'Date: {formatted_date}')
                    ui.label(f'Status: {status}')

                    ui.label(
                        f'Total: ₹{total:.2f}'
                    ).classes('font-bold')

                    ui.separator()

                    items=get_order_items(order_id)

                    for item in items:

                        vegetable_name,quantity,unit,price,subtotal=item

                        with ui.row().classes(
                            'w-full justify-between'
                        ):
                            ui.label(
                                f'{vegetable_name} - {quantity:g} {unit}'
                            )

                            ui.label(
                                f'₹{subtotal:.2f}'
                            )

    filter_type.on_value_change(
        lambda _:load_history()
    )

    selected_date.on_value_change(
        lambda _:load_history()
    )

    ui.button(
        'Apply Filter',
        on_click=load_history,
        icon='filter_list'
    ).classes('primary-button mt-3')

    load_history()


storage_secret = os.getenv("STORAGE_SECRET")

if not storage_secret:
    raise RuntimeError("STORAGE_SECRET is missing from configuration")

ui.run(
    host="0.0.0.0",
    port=int(os.getenv("PORT", "8080")),
    storage_secret=storage_secret,
    reload=False,
    show=False,
    title="VeggieMart"
)
