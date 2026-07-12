from django.shortcuts import redirect, render, get_object_or_404
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from .forms import EventForm
from .models import Event, Bookings


def home(request):
    context = {'events': Event.objects.filter(dnt__gte=timezone.now()).order_by('dnt')}
    return render(request, 'home.html', context)


def event_list(request):
    """Alias for home — upcoming events only."""
    return home(request)


def event_detail(request, event_id):
    event = get_object_or_404(Event, pk=event_id)
    bookings = event.bookings.select_related('participant').order_by('booked_at')

    booked_user_ids = list(bookings.values_list('participant_id', flat=True))

    user_has_joined = False
    my_seat_index = -1

    if request.user.is_authenticated:
        if request.user.id in booked_user_ids:
            user_has_joined = True
            my_seat_index = booked_user_ids.index(request.user.id)

    context = {
        'event': event,
        'user_has_joined': user_has_joined,
        'my_seat_index': my_seat_index,
        'seat_range': range(event.total_seats),
        'attendees': bookings,
    }
    return render(request, 'event_detail.html', context)


@login_required
def create_event(request):
    form = EventForm()
    if request.method == 'POST':
        form = EventForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.organizer = request.user
            obj.save()
            messages.success(request, f"Event '{obj.name}' created successfully!")
            return redirect('home')
        else:
            messages.error(request, "Please correct the errors below.")
    context = {'form': form}
    return render(request, 'event_form.html', context)


@login_required
def join_event(request, event_id):
    event = get_object_or_404(Event, pk=event_id)

    if event.dnt < timezone.now():
        messages.error(request, "This event has already started.")
        return redirect('home')

    if request.method != 'POST':
        return redirect('event_detail', event_id=event_id)

    already_joined = Bookings.objects.filter(
        event=event, participant=request.user
    ).exists()

    if already_joined:
        messages.warning(request, "You've already joined this event.")
    elif event.bookings.count() >= event.total_seats:
        messages.error(request, "Sorry, this event is full.")
    else:
        Bookings.objects.create(event=event, participant=request.user)
        messages.success(request, f"You're in! Seat reserved for {event.name}.")

        if request.user.email:
            send_mail(
                subject=f"Booking confirmed: {event.name}",
                message=(
                    f"Hi {request.user.username},\n\n"
                    f"Your seat for '{event.name}' on "
                    f"{event.dnt.strftime('%b %d, %Y %I:%M %p')} at {event.venue} "
                    f"is confirmed.\n\nSee you there!"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[request.user.email],
                fail_silently=True,
            )

    return redirect('event_detail', event_id=event.id)


@login_required
def cancel_event(request, event_id):
    event = get_object_or_404(Event, pk=event_id)

    if request.method != 'POST':
        return redirect('event_detail', event_id=event.id)

    # Check permission BEFORE touching anything
    if event.organizer != request.user:
        messages.warning(request, "You don't have permission to cancel this event.")
        return redirect('event_detail', event_id=event.id)

    # Collect emails and metadata before deletion
    emails = [
        booking.participant.email
        for booking in event.bookings.select_related('participant').all()
        if booking.participant and booking.participant.email
    ]
    event_name = event.name
    event_dnt = event.dnt
    event_venue = event.venue

    event.delete()

    if emails:
        send_mail(
            subject=f"Event Cancelled: {event_name}",
            message=(
                f"Hi,\n\n"
                f"The event '{event_name}' scheduled on "
                f"{event_dnt.strftime('%b %d, %Y %I:%M %p')} at {event_venue} "
                f"has been cancelled by the organizer.\n\n"
                f"Contact the organizer for further details."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=emails,
            fail_silently=True,
        )

    messages.success(request, f"Your event '{event_name}' has been cancelled.")
    return redirect('home')


@login_required
def cancel_seat(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    booking = Bookings.objects.filter(event=event, participant=request.user).first()

    if booking:
        booking.delete()
        messages.success(request, f"Your seat for {event.name} has been cancelled.")
    else:
        messages.warning(request, "You don't have a booking for this event.")

    return redirect('event_detail', event_id=event.id)


@login_required
def my_bookings(request):
    bookings = Bookings.objects.filter(participant=request.user).select_related('event')
    context = {'bookings': bookings, 'now': timezone.now()}
    return render(request, 'my_bookings.html', context)


@login_required
def my_events(request):
    events = Event.objects.filter(organizer=request.user)
    context = {'events': events}
    return render(request, 'my_events.html', context)
