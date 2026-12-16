from nicegui import ui,app
import os
import hmac
from datetime import date,timedelta
from dotenv import load_dotenv

from email_service import send_email
from nicegui import run
from email.utils import parseaddr

load_dotenv()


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

    if not admin_exists():
        ui.navigate.to('/admin/setup')
        return 


    if is_admin_logged_in():
        ui.navigate.to('/admin')
        return

    with ui.card().classes('absolute-center w-96'):
        ui.label('VeggieMart Admin Login').classes(
            'text-2xl font-bold'
        )

        username=ui.input('Username').classes('w-full')
        password=ui.input('Password',password=True,password_toggle_button=True).classes('w-full')

        def login():
            entered_username=(username.value or '').strip()
            entered_password=password.value or ''

            try:
                session_version=authenticate_admin(
                    entered_username,entered_password
                )
            except ValueError:
                ui.notify(
                    'Unable to log in. Please try again later.',
                    type='negative'
                )
                return

            



            if session_version is not None:
                app.storage.user['is_admin']=True
                app.storage.user['admin_username']=entered_username
                app.storage.user['session_version']=session_version

                ui.notify(
                    'Login successful!',type='positive'
                )

                ui.navigate.to('/admin')
            else:
                ui.notify(
                    'Invalid username or password',type='negative'
                )

        ui.button('Login',on_click=login).classes('w-full')
        ui.link(
            'Forgot Password?',
            '/admin/forgot-password'
        ).classes('self-center text-blue-600')

    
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

    if is_admin_logged_in():
        ui.navigate.to('/admin')
        return

    with ui.card().classes('absolute-center w-96'):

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

    with ui.card().classes('absolute-center w-96'):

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

    if not require_admin():
        return

    with ui.card().classes('absolute-center w-96'):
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

    if admin_exists():
        ui.navigate.to('/admin/login')
        return

    with ui.card().classes('absolute-center w-96'):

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

    with ui.column().classes(
        'w-full min-h-screen items-center justify-center bg-green-50 p-4'
    ):

        with ui.card().classes(
            'w-full max-w-md p-6 rounded-xl shadow-lg gap-4'
        ):

            ui.label('VeggieMart').classes(
                'text-4xl font-bold text-green-700 self-center'
            )

            ui.label('Fresh vegetables, fresh every day.').classes(
                'text-gray-500 self-center'
            )

            ui.separator()

            ui.label('Welcome to VeggieMart!').classes(
                'text-2xl font-semibold'
            )

            ui.label('Enter your details to start shopping')

            name_input = ui.input(
                'Your Name',
                placeholder='Enter your name'
            ).classes('w-full')

            place_input = ui.input(
                'Your Place',
                placeholder='Enter your village or locality'
            ).classes('w-full')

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

                ui.navigate.to('/shop')

            ui.button(
                'Start Shopping',
                on_click=start_shopping,
                icon='shopping_cart',
                color='positive'
            ).classes('w-full')

            ui.label(
                'Your details will be saved with your order.'
            ).classes('text-sm text-gray-500')

            ui.separator()

            ui.link(
                'Admin Login',
                '/admin/login'
            ).classes('self-center text-gray-600')


@ui.page('/admin')
def admin_page():
    if not require_admin():
        return

    ui.button('Logout',on_click=admin_logout)


    with ui.column().classes(
        'w-full min-h-screen bg-green-50'
    ):

        # ---------------- HEADER ----------------

        with ui.row().classes(
            'w-full items-center justify-between px-10 py-4 bg-white shadow-sm'
        ):

            ui.label(
                'VeggieMart Admin'
            ).classes(
                'text-2xl font-bold text-green-700'
            )

            ui.button(
                'View Orders',
                on_click=lambda:ui.navigate.to('/admin/orders'),
                icon='shopping_cart'
            ).classes('mt-4')

            ui.button(
                'Purchase History',
                on_click=lambda:ui.navigate.to('/admin/history'),
                icon='history'
            ).classes('mt-4')

            ui.button('Change Password',on_click=lambda:ui.navigate.to('/admin/change-password'),icon='lock').classes('mt-4')

            ui.button(
                'Recovery Email',
                on_click=lambda: ui.navigate.to('/admin/recovery-email'),
                icon='email'
            ).classes('mt-4')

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
                'w-full max-w-lg p-6 rounded-xl shadow-md'
            ):

                ui.label(
                    'Add Vegetable'
                ).classes(
                    'text-2xl font-semibold'
                )

                name_input = ui.input(
                    'Vegetable Name'
                ).classes(
                    'w-full'
                )

                unit_input = ui.select(
                    ['kg', 'gram', 'piece', 'bunch'],
                    label='Unit'
                ).classes(
                    'w-full'
                )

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

            ## ==================================================
            ### VEGETABLE LIST ###
            ## ==================================================

            @ui.refreshable
            def vegetable_list():

                rows = get_vegetables()

                with ui.column().classes(
                    'w-full max-w-2xl gap-3'
                ):

                    ui.label(
                        'Vegetables'
                    ).classes(
                        'text-2xl font-semibold'
                    )

                    if not rows:

                        ui.label(
                            'No vegetables added yet.'
                        ).classes(
                            'text-gray-500'
                        )

                    for vegetable in rows:

                        vegetable_id = vegetable[0]
                        name = vegetable[1]
                        unit = vegetable[2]
                        active = vegetable[3]

                        with ui.card().classes(
                            'w-full p-4 rounded-lg shadow-sm'
                        ):

                            with ui.row().classes(
                                'w-full items-center justify-between'
                            ):

                                # Vegetable information
                                with ui.column().classes(
                                    'gap-1'
                                ):

                                    ui.label(
                                        name
                                    ).classes(
                                        'text-lg font-semibold'
                                    )

                                    ui.label(
                                        f'Unit: {unit}'
                                    ).classes(
                                        'text-gray-500'
                                    )

                                    if active == 1:

                                        ui.label(
                                            'Active'
                                        ).classes(
                                            'text-green-600 font-semibold'
                                        )

                                    else:

                                        ui.label(
                                            'Inactive'
                                        ).classes(
                                            'text-red-500 font-semibold'
                                        )

                                # Buttons
                                with ui.row().classes(
                                    'gap-2 items-center'
                                ):

                                    ui.button(
                                        'Edit',
                                        on_click=lambda v=vegetable:
                                            open_edit_dialog(v)
                                    ).props(
                                        'outline'
                                    )

                                    if active == 1:

                                        ui.button(
                                            'Deactivate',
                                            on_click=lambda vegetable_id=vegetable_id:
                                                change_status(
                                                    vegetable_id,
                                                    0
                                                )
                                        ).props(
                                            'outline color=negative'
                                        )

                                    else:

                                        ui.button(
                                            'Activate',
                                            on_click=lambda vegetable_id=vegetable_id:
                                                change_status(
                                                    vegetable_id,
                                                    1
                                                )
                                        ).props(
                                            'outline color=positive'
                                        )

            vegetable_list()


            @ui.refreshable
            def today_stock_section():

                rows = get_today_stock()

                with ui.column().classes(
                    'w-full max-w-3xl gap-4'
                ):

                    ui.label(
                        "Today's Stock"
                    ).classes(
                        'text-3xl font-bold text-green-800'
                    )

                    ui.label(
                        'Set today\'s price and availability'
                    ).classes(
                        'text-gray-500'
                    )

                    if not rows:

                        ui.label(
                            'No active vegetables available.'
                        ).classes(
                            'text-gray-500'
                        )

                    for row in rows:

                        vegetable_id = row[0]
                        name = row[1]
                        unit = row[2]
                        current_price = row[3]
                        current_available = row[4]

                        with ui.card().classes(
                            'w-full p-5 rounded-xl shadow-sm'
                        ):

                            with ui.row().classes(
                                'w-full items-center justify-between gap-4'
                            ):

                                with ui.column().classes(
                                    'gap-1'
                                ):

                                    ui.label(
                                        name
                                    ).classes(
                                        'text-xl font-semibold'
                                    )

                                    ui.label(
                                        f'Unit: {unit}'
                                    ).classes(
                                        'text-gray-500'
                                    )

                                price_input = ui.number(
                                    label='Today Price',
                                    value=current_price,
                                    min=0,
                                    step=1
                                ).classes(
                                    'w-40'
                                )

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
                                        1
                                        if available_switch.value
                                        else 0
                                    )

                                    try:

                                        set_daily_stock(
                                            vegetable_id,
                                            price,
                                            available
                                        )

                                        ui.notify(
                                            'Today\'s stock updated',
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
                                    on_click=save_stock
                                ).classes(
                                    'bg-green-600 text-white'
                                )
            today_stock_section()




# Shop Page

@ui.page('/shop')
def shop_page():

    if not require_customer():
        return

    if 'cart' not in app.storage.user:
        app.storage.user['cart']=[]

    with ui.column().classes(
        'w-full min-h-screen bg-green-50'
    ):

        #------Header----

        with ui.row().classes(
            'w-full items-center justify-between px-8 py-4 bg-white shadow-sm'
        ):
            ui.label('VeggieMart').classes(
                'text-3xl fot-bold text-green-700'
            )

            ui.label(
                f"Welcome, {app.storage.user['customer_name']}"
            ).classes('text-lg font-semibold text-green-700')

            ui.button(
                'Cart',
                on_click=lambda:ui.navigate.to('/cart'),
                icon='shopping_cart'
            ).classes('bg-green-600 text-white')

        #------Main Content-------


        with ui.column().classes(
            'w-full items-center px-6 py-10 gap-6'
        ):

            ui.label("Today's Vegetables").classes(
                'text-4xl font-bold text-green-800'
            )

            ui.label('Choose from vegetables available today').classes(
                'text-gray-500 text-lg'
            )

            vegetables=get_available_vegetables_today()

            if not vegetables:

                ui.label('No vegetables right now').classes(
                    'text-gray-500 text-lg mt-8'
                )

            else:

                with ui.row().classes(
                    'w-full max-w-5xl gap-5 justify-center'
                ):
                    for vegetable in vegetables:

                        stock_id=vegetable[0]
                        vegetable_id=vegetable[1]
                        name=vegetable[2]
                        unit=vegetable[3]
                        price=vegetable[4]

                        def add_to_cart(
                                stock_id=stock_id,
                                vegetable_id=vegetable_id,
                                name=name,
                                unit=unit,
                                price=price
                        ):

                            cart=app.storage.user['cart']

                            already_added=any(
                                item['vegetable_id']==vegetable_id
                                for item in cart
                            )

                            if already_added:
                                ui.notify(
                                    f'{name} is already in your cart',
                                    type='warning'
                                )
                                return

                            cart.append({
                                'stock_id':stock_id,
                                'vegetable_id':vegetable_id,
                                'name':name,
                                'unit':unit,
                                'price':price,
                                'quantity':1,
                                'selected_unit':unit
                            })

                            app.storage.user['cart']=cart

                            ui.notify(
                                f'{name} added to cart',
                                type='positive'
                            )



                        with ui.card().classes(
                            'w-64 p-5 rounded-xl shadow-md'
                        ):
                            ui.label(name).classes(
                                'text-2xl font-semibold text-green-800'
                            )
                            ui.label(f'{price} per {unit}').classes(
                                'text-lg font-medium'
                            )

                            ui.label('Available today').classes(
                                'text-green-600 font-semibold'
                            )

                        ui.button(
                            'Add to Cart',
                            on_click=add_to_cart
                        ).classes(
                            'w-full p-5 bg-green-600 text-white mt-4'
                        )




@ui.page('/cart')
def cart_page():

    if not require_customer():
        return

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
            'w-full items-center justify-between px-8 py-4 bg-white shadow-sm'
        ):
            ui.label('Your Cart').classes(
                'text-3xl font-bold text-green-700'
            )

            ui.button(
                'Back to Shop',
                on_click=lambda: ui.navigate.to('/shop')
            ).props('outline')

        # ---------- CART CONTENT ----------

        with ui.column().classes(
            'w-full items-center px-6 py-10 gap-5'
        ):

            ui.label('Your Selected Vegetables').classes(
                'text-3xl font-bold text-green-800'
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
                            'w-full p-5 rounded-xl shadow-sm gap-4'
                        ):

                            # ---------- NAME AND PRICE ----------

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
                                icon='delete',
                                on_click=lambda vegetable_id=vegetable_id:
                                remove_from_cart(vegetable_id)
                            ).props(
                                'outline color=negative'
                            ).classes(
                                'self-end'
                            )

                            # ---------- ITEM TOTAL ----------

                            item_total = ui.label(
                                f'Item Total: ₹{price:.2f}'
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
                    # Outside the vegetable loop

                    with ui.card().classes(
                        'w-full p-5 rounded-xl shadow-sm bg-green-100'
                    ):

                        grand_total_label = ui.label(
                            f"Grand Total: ₹{sum(item_totals.values()):.2f}"
                        ).classes(
                            'text-2xl font-bold text-green-800'
                        )


                    #------------PLACE ORDER FUNCTION--------
                    with ui.card().classes('w-full max-w-lg mt-4'):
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
                            'Place order',
                            on_click=submit_order,
                            color='positive'
                        ).classes('w-full')

                          
@ui.page('/order-confirmation')
def order_confirmation():

    if not require_customer():
        return

    order_id = app.storage.user.get('last_order_id')

    if order_id is None:
        ui.navigate.to('/shop')
        return

    name = app.storage.user['customer_name']
    place = app.storage.user['customer_place']

    with ui.column().classes(
        'w-full min-h-screen items-center justify-center bg-green-50 p-4'
    ):

        with ui.card().classes(
            'w-full max-w-md p-6 rounded-xl shadow-lg items-center gap-4'
        ):

            ui.icon('check_circle').classes(
                'text-7xl text-green-600'
            )

            ui.label('Order Placed Successfully!').classes(
                'text-2xl font-bold text-green-700 text-center'
            )

            ui.label(
                'Thank you for shopping with VeggieMart.'
            ).classes('text-gray-500 text-center')

            ui.separator()

            ui.label('Your Order Number')

            ui.label(f'#{order_id}').classes(
                'text-4xl font-bold text-green-800'
            )

            ui.label(f'Customer: {name}')
            ui.label(f'Place: {place}')

            ui.separator()

            ui.label(
                'Your order has been received by the shop.'
            ).classes('text-center')

            ui.button(
                'Continue Shopping',
                on_click=lambda: ui.navigate.to('/shop'),
                color='positive'
            ).classes('w-full')

            def finish_shopping():

                app.storage.user.pop('customer_name', None)
                app.storage.user.pop('customer_place', None)
                app.storage.user.pop('last_order_id', None)

                ui.navigate.to('/')

            ui.button(
                'Back to Home',
                on_click=finish_shopping
            ).props('outline').classes('w-full')


@ui.page('/admin/orders')
def admin_orders():
    if not require_admin():
        return



    ui.label('Incoming Orders').classes('text-2xl font-bold')

    ui.button('Back to Admin',on_click=lambda:ui.navigate.to('/admin'),icon='arrow_back')

    orders=get_orders()

    if not orders:
        ui.label('No pending orders').classes(
            'text-gray-500 mt-4'
        )
        return

    for order in orders:
        order_id,customer_name,customer_place,order_date,total,status=order

        with ui.card().classes('w-full max-w-lg mt-4'):
            ui.label(f'Order #{order_id}').classes('text-lg font-bold')
            ui.label(f'Customer: {customer_name}')
            ui.label(f'Place: {customer_place}')
            ui.label(f'Date: {order_date}')
            ui.label(f'Total: ₹{total:.2f}')
            ui.label(f'Status: {status}')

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

            if status=='Pending':
                ui.button(
                    'Start Preparing',
                    on_click=lambda fn=change_status: fn('Preparing'),
                    color='primary'
                )

            elif status=='Preparing':
                ui.button(
                    'Mark Completed',
                    on_click=lambda fn=change_status:fn('Completed'),
                    color='positive'
                )



@ui.page('/admin/history')
def admin_history():
    if not require_admin():
        return



    ui.label('Purchase History').classes(
        'text-2xl font-bold'
    )

    ui.button('Back to Admin',
              on_click=lambda:ui.navigate.to('/admin'))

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
            with ui.card().classes('p-4'):
                ui.label("Total Orders").classes('text-gray-500')
                ui.label(str(total_orders)).classes('text-2xl font-bold')

            with ui.card().classes('p-4'):
                ui.label('Total Revenue').classes('text-gray-500')
                ui.label(f'₹{total_revenue:.2f}').classes('text-2xl font-bold')

            with ui.card().classes('p-4'):
                ui.label('Average Order Value').classes('text-gray-500')
                ui.label(f'₹{average_order_value:.2f}').classes('text-2xl font-bold')



        with orders_container:

            if not orders:
                ui.label(
                    'No orders found for this period'
                ).classes('text-gray-500 mt-4')

                return

            for order in orders:

                order_id,customer_name,customer_place,order_date,total,status=order

                with ui.card().classes('w-full mt-3'):

                    ui.label(f'Order #{order_id}').classes(
                        'text-lg font-bold'
                    )

                    ui.label(f'Customer: {customer_name}')
                    ui.label(f'Place:{customer_place or "Not recorded"}')
                    ui.label(f'Date: {order_date}')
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
        color='primary'
    ).classes('mt-3')

    load_history()


storage_secret = os.getenv("STORAGE_SECRET")

if not storage_secret:
    raise RuntimeError("STORAGE_SECRET is missing from configuration")

ui.run(
    host="0.0.0.0",
    port=int(os.getenv("PORT", "8080")),
    storage_secret=storage_secret
)
