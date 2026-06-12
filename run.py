from app import create_app, db
from app.models.user import User
from app.models.property import Property
from app.models.owner import Owner
from app.models.sales import SalesTransaction, Payment
from app.models.request import ResidentRequest
from app.models.activity import ActivityLog

app = create_app('development')


@app.shell_context_processor
def make_shell_context():
    """Make database models available in flask shell."""
    return {
        'db': db,
        'User': User,
        'Property': Property,
        'Owner': Owner,
        'SalesTransaction': SalesTransaction,
        'Payment': Payment,
        'ResidentRequest': ResidentRequest,
        'ActivityLog': ActivityLog
    }


if __name__ == '__main__':
    app.run(debug=True, port=5000)
